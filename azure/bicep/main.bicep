// Azure Container Apps 完整部署模板
// 使用命令: az deployment group create --resource-group turabian-checker-rg --template-file main.bicep

@description('应用程序名称')
param appName string = 'turabian-checker'

@description('Azure区域')
param location string = resourceGroup().location

@description('环境类型 (dev, staging, prod)')
@allowed(['dev', 'staging', 'prod'])
param environmentType string = 'prod'

@description('容器镜像URL')
param containerImage string = 'YOUR_ACR_NAME.azurecr.io/turabian-checker:latest'

@description('容器注册表服务器')
param acrServer string = 'YOUR_ACR_NAME.azurecr.io'

@description('容器注册表用户名')
param acrUsername string = 'YOUR_ACR_USERNAME'

@secure()
@description('容器注册表密码')
param acrPassword string

@secure()
@description('Flask应用密钥')
param flaskSecretKey string = newGuid()

// 变量定义
var resourceNames = {
  containerApp: '${appName}-app'
  environment: '${appName}-env'
  logAnalytics: '${appName}-logs'
  acr: length(acrServer) > 0 ? acrServer : '${appName}acr${uniqueString(resourceGroup().id)}'
}

var environmentConfig = {
  dev: {
    minReplicas: 0
    maxReplicas: 2
    cpu: '0.25'
    memory: '0.5Gi'
  }
  staging: {
    minReplicas: 1
    maxReplicas: 5
    cpu: '0.5'
    memory: '1Gi'
  }
  prod: {
    minReplicas: 1
    maxReplicas: 10
    cpu: '0.5'
    memory: '1Gi'
  }
}

// Log Analytics工作区
resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: resourceNames.logAnalytics
  location: location
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
  }
}

// Container Apps环境
resource containerAppEnvironment 'Microsoft.App/managedEnvironments@2023-05-01' = {
  name: resourceNames.environment
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalytics.properties.customerId
        sharedKey: logAnalytics.listKeys().primarySharedKey
      }
    }
  }
}

// Container App
resource containerApp 'Microsoft.App/containerApps@2023-05-01' = {
  name: resourceNames.containerApp
  location: location
  properties: {
    managedEnvironmentId: containerAppEnvironment.id
    configuration: {
      activeRevisionsMode: 'single'
      ingress: {
        external: true
        targetPort: 8000
        traffic: [
          {
            latestRevision: true
            weight: 100
          }
        ]
        corsPolicy: {
          allowedOrigins: ['*']
          allowedMethods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS']
          allowedHeaders: ['*']
        }
      }
      secrets: [
        {
          name: 'flask-secret-key'
          value: flaskSecretKey
        }
        {
          name: 'acr-password'
          value: acrPassword
        }
      ]
      registries: [
        {
          server: acrServer
          username: acrUsername
          passwordSecretRef: 'acr-password'
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'turabian-checker'
          image: containerImage
          env: [
            {
              name: 'FLASK_ENV'
              value: 'production'
            }
            {
              name: 'FLASK_SECRET_KEY'
              secretRef: 'flask-secret-key'
            }
            {
              name: 'PORT'
              value: '8000'
            }
            {
              name: 'PYTHONPATH'
              value: '/app:/app/src'
            }
          ]
          resources: {
            cpu: json(environmentConfig[environmentType].cpu)
            memory: environmentConfig[environmentType].memory
          }
          probes: [
            {
              type: 'startup'
              httpGet: {
                path: '/status'
                port: 8000
              }
              initialDelaySeconds: 10
              periodSeconds: 10
              failureThreshold: 10
            }
            {
              type: 'liveness'
              httpGet: {
                path: '/status'
                port: 8000
              }
              initialDelaySeconds: 30
              periodSeconds: 30
            }
            {
              type: 'readiness'
              httpGet: {
                path: '/status'
                port: 8000
              }
              initialDelaySeconds: 5
              periodSeconds: 5
            }
          ]
        }
      ]
      scale: {
        minReplicas: environmentConfig[environmentType].minReplicas
        maxReplicas: environmentConfig[environmentType].maxReplicas
        rules: [
          {
            name: 'http-scaler'
            http: {
              metadata: {
                concurrentRequests: '10'
              }
            }
          }
        ]
      }
    }
  }
}

// 输出应用URL
output appUrl string = 'https://${containerApp.properties.configuration.ingress.fqdn}'
output appName string = containerApp.name
output environmentName string = containerAppEnvironment.name
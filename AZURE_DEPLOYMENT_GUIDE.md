# Turabian格式校验系统 - Azure部署指南

## 📋 目录
1. [准备工作](#准备工作)
2. [方法1: 一键部署（推荐）](#方法1-一键部署)
3. [方法2: 手动部署](#方法2-手动部署)
4. [部署后配置](#部署后配置)
5. [监控和维护](#监控和维护)
6. [故障排除](#故障排除)

## 🚀 准备工作

### 必需工具
- [Azure CLI](https://docs.microsoft.com/en-us/cli/azure/install-azure-cli) (最新版本)
- [Docker](https://docs.docker.com/get-docker/) (用于构建镜像)
- Azure订阅账号

### 验证安装
```bash
# 验证Azure CLI
az --version

# 验证Docker
docker --version

# 登录Azure
az login
```

## 🎯 方法1: 一键部署（推荐）

### 快速开始
```bash
# 1. 给部署脚本执行权限
chmod +x azure/deploy.sh

# 2. 运行部署脚本
./azure/deploy.sh
```

### 部署过程说明
脚本会自动执行以下操作：
1. ✅ 检查必需工具
2. ✅ 创建Azure资源组
3. ✅ 创建Azure Container Registry (ACR)
4. ✅ 构建并推送Docker镜像
5. ✅ 部署Azure Container Apps
6. ✅ 配置自动扩展和健康检查

### 预期输出
```
=== Turabian格式校验系统 - Azure部署脚本 ===
配置信息:
  资源组: turabian-checker-rg
  位置: eastasia
  应用名称: turabian-checker
  容器注册表: turabian-checkeracr123456

✅ 部署成功完成! 🎉

=== 部署信息 ===
应用URL: https://turabian-checker-app.randomstring.eastasia.azurecontainerapps.io
应用名称: turabian-checker-app
资源组: turabian-checker-rg
容器注册表: turabian-checkeracr123456.azurecr.io
```

## 🔧 方法2: 手动部署

如果您希望更多控制权，可以手动执行每个步骤：

### Step 1: 创建资源组
```bash
RESOURCE_GROUP="turabian-checker-rg"
LOCATION="eastasia"  # 或选择其他区域

az group create --name $RESOURCE_GROUP --location $LOCATION
```

### Step 2: 创建容器注册表
```bash
ACR_NAME="turabianacr$(date +%s | tail -c 6)"

az acr create \
    --resource-group $RESOURCE_GROUP \
    --name $ACR_NAME \
    --sku Basic \
    --admin-enabled true
```

### Step 3: 构建并推送镜像
```bash
# 获取ACR信息
ACR_SERVER=$(az acr show --name $ACR_NAME --query loginServer -o tsv)
ACR_PASSWORD=$(az acr credential show --name $ACR_NAME --query passwords[0].value -o tsv)

# 登录ACR
az acr login --name $ACR_NAME

# 构建镜像
cd web_app
docker build -t turabian-checker:latest .

# 标记并推送镜像
docker tag turabian-checker:latest $ACR_SERVER/turabian-checker:latest
docker push $ACR_SERVER/turabian-checker:latest
```

### Step 4: 部署Container Apps
```bash
# 使用Bicep模板部署
az deployment group create \
    --resource-group $RESOURCE_GROUP \
    --template-file azure/bicep/main.bicep \
    --parameters \
        appName="turabian-checker" \
        containerImage="$ACR_SERVER/turabian-checker:latest" \
        acrServer="$ACR_SERVER" \
        acrPassword="$ACR_PASSWORD"
```

## ⚙️ 部署后配置

### 自定义域名（可选）
```bash
# 添加自定义域名
az containerapp hostname add \
    --hostname "yourdomain.com" \
    --resource-group $RESOURCE_GROUP \
    --name turabian-checker-app
```

### 环境变量配置
```bash
# 添加或更新环境变量
az containerapp update \
    --name turabian-checker-app \
    --resource-group $RESOURCE_GROUP \
    --set-env-vars "NEW_ENV_VAR=value"
```

### SSL证书配置
Azure Container Apps自动提供免费SSL证书，无需额外配置。

## 📊 监控和维护

### 查看应用日志
```bash
# 实时查看日志
az containerapp logs show \
    --name turabian-checker-app \
    --resource-group $RESOURCE_GROUP \
    --follow

# 查看最近日志
az containerapp logs show \
    --name turabian-checker-app \
    --resource-group $RESOURCE_GROUP \
    --tail 100
```

### 应用状态检查
```bash
# 查看应用状态
az containerapp show \
    --name turabian-checker-app \
    --resource-group $RESOURCE_GROUP \
    --query properties.latestReadyRevisionName

# 查看副本状态
az containerapp revision list \
    --name turabian-checker-app \
    --resource-group $RESOURCE_GROUP
```

### 更新应用
```bash
# 重新构建并推送新镜像
docker build -t turabian-checker:v2 .
docker tag turabian-checker:v2 $ACR_SERVER/turabian-checker:v2
docker push $ACR_SERVER/turabian-checker:v2

# 更新Container App
az containerapp update \
    --name turabian-checker-app \
    --resource-group $RESOURCE_GROUP \
    --image $ACR_SERVER/turabian-checker:v2
```

## 💰 成本优化

### 自动扩展配置
应用已配置为：
- **最小副本数**: 0（无流量时缩减到0）
- **最大副本数**: 10
- **扩展条件**: 并发请求数 > 10

### 成本估算
- **Container Apps**: ~$0.000024/秒/GB内存 + $0.000012/秒/vCPU
- **Container Registry**: ~$5/月 (Basic SKU)
- **Log Analytics**: ~$2.3/GB数据

预计每月成本：**$10-30** (取决于使用量)

## 🔍 故障排除

### 常见问题

#### 1. 镜像构建失败
```bash
# 检查Docker守护进程状态
docker info

# 清理Docker缓存
docker system prune -f
```

#### 2. ACR推送失败
```bash
# 重新登录ACR
az acr login --name $ACR_NAME

# 检查ACR权限
az acr credential show --name $ACR_NAME
```

#### 3. 应用启动失败
```bash
# 查看详细错误日志
az containerapp logs show \
    --name turabian-checker-app \
    --resource-group $RESOURCE_GROUP \
    --tail 200
```

#### 4. 健康检查失败
检查应用的 `/status` 端点是否正常响应：
```bash
# 测试健康检查端点
curl -f https://your-app-url.azurecontainerapps.io/status
```

### 调试命令
```bash
# 查看Container App配置
az containerapp show \
    --name turabian-checker-app \
    --resource-group $RESOURCE_GROUP

# 查看环境变量
az containerapp show \
    --name turabian-checker-app \
    --resource-group $RESOURCE_GROUP \
    --query properties.template.containers[0].env

# 查看资源使用情况
az monitor metrics list \
    --resource /subscriptions/YOUR_SUBSCRIPTION/resourceGroups/$RESOURCE_GROUP/providers/Microsoft.App/containerApps/turabian-checker-app \
    --metric CpuPercentage,MemoryPercentage
```

## 🔄 CI/CD集成

### GitHub Actions示例
创建 `.github/workflows/azure-deploy.yml`:

```yaml
name: Deploy to Azure Container Apps

on:
  push:
    branches: [ main ]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    
    - name: Login to Azure
      uses: azure/login@v1
      with:
        creds: ${{ secrets.AZURE_CREDENTIALS }}
    
    - name: Build and push to ACR
      run: |
        az acr build --registry ${{ secrets.ACR_NAME }} \
                     --image turabian-checker:${{ github.sha }} \
                     ./web_app
    
    - name: Deploy to Container Apps
      run: |
        az containerapp update \
          --name turabian-checker-app \
          --resource-group turabian-checker-rg \
          --image ${{ secrets.ACR_NAME }}.azurecr.io/turabian-checker:${{ github.sha }}
```

## 🛡️ 安全建议

1. **启用网络隔离**
2. **配置WAF（Web Application Firewall）**
3. **启用Azure Key Vault管理密钥**
4. **定期更新依赖包**
5. **启用Azure Monitor警报**

## 📞 支持

如果遇到问题：
1. 查看[Azure Container Apps文档](https://docs.microsoft.com/azure/container-apps/)
2. 检查[故障排除](#故障排除)部分
3. 查看应用日志获取详细错误信息

---

🎉 **恭喜！您的Turabian格式校验系统已成功部署到Azure！**
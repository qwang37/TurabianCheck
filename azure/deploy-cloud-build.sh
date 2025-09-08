#!/bin/bash

# Azure Cloud Build 部署脚本 - Turabian格式校验系统
# 使用Azure Container Registry构建服务，无需本地Docker
# 使用方法: chmod +x deploy-cloud-build.sh && ./deploy-cloud-build.sh

set -e  # 遇到错误时退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_info() { echo -e "${BLUE}ℹ️  $1${NC}"; }
print_success() { echo -e "${GREEN}✅ $1${NC}"; }
print_warning() { echo -e "${YELLOW}⚠️  $1${NC}"; }
print_error() { echo -e "${RED}❌ $1${NC}"; }

print_info "=== Turabian格式校验系统 - Azure云端构建部署 ==="
print_info "🔥 使用Azure Container Registry构建服务，无需本地Docker"

# 检查Azure CLI
if ! command -v az &> /dev/null; then
    print_error "Azure CLI 未安装. 请先安装: https://docs.microsoft.com/en-us/cli/azure/install-azure-cli"
    exit 1
fi

# 配置变量
RESOURCE_GROUP="turabian-checker-rg"
LOCATION="eastasia"  # 可以修改为其他区域
APP_NAME="turabian-checker"
# ACR名称不能包含连字符，只能包含字母数字
ACR_NAME="turabianacr$(date +%s | tail -c 6)"
IMAGE_NAME="turabian-checker"
ENVIRONMENT_TYPE="prod"  # dev, staging, prod

print_info "配置信息:"
echo "  资源组: $RESOURCE_GROUP"
echo "  位置: $LOCATION"
echo "  应用名称: $APP_NAME"
echo "  容器注册表: $ACR_NAME"
echo "  部署方式: Azure云端构建 (无需本地Docker)"
echo ""

# 询问用户确认
read -p "是否继续部署? (y/N): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    print_info "部署已取消"
    exit 0
fi

# 检查Azure登录状态
print_info "检查Azure登录状态..."
if ! az account show &> /dev/null; then
    print_warning "需要登录Azure"
    az login
fi

SUBSCRIPTION_ID=$(az account show --query id -o tsv)
print_success "已登录Azure，订阅ID: $SUBSCRIPTION_ID"

# 创建资源组
print_info "创建资源组..."
if az group show --name $RESOURCE_GROUP &> /dev/null; then
    print_warning "资源组 $RESOURCE_GROUP 已存在"
else
    az group create --name $RESOURCE_GROUP --location $LOCATION
    print_success "资源组创建成功"
fi

# 创建Azure Container Registry
print_info "创建Azure Container Registry..."
if az acr show --name $ACR_NAME --resource-group $RESOURCE_GROUP &> /dev/null; then
    print_warning "ACR $ACR_NAME 已存在"
else
    az acr create \
        --resource-group $RESOURCE_GROUP \
        --name $ACR_NAME \
        --sku Basic \
        --admin-enabled true
    print_success "ACR创建成功"
fi

# 获取ACR登录信息
print_info "获取ACR登录信息..."
ACR_SERVER=$(az acr show --name $ACR_NAME --query loginServer -o tsv)
ACR_USERNAME=$(az acr credential show --name $ACR_NAME --query username -o tsv)
ACR_PASSWORD=$(az acr credential show --name $ACR_NAME --query passwords[0].value -o tsv)

print_success "ACR信息获取成功: $ACR_SERVER"

# 使用Azure Container Registry构建服务构建镜像
print_info "🏗️ 使用Azure云端构建服务构建Docker镜像..."
print_info "这可能需要几分钟时间，请耐心等待..."

az acr build \
    --registry $ACR_NAME \
    --image $IMAGE_NAME:latest \
    --file web_app/Dockerfile \
    .

if [ $? -eq 0 ]; then
    print_success "🎉 镜像构建成功！"
else
    print_error "镜像构建失败，请检查错误信息"
    exit 1
fi

# 生成Flask密钥
FLASK_SECRET_KEY=$(openssl rand -hex 32)

# 准备部署参数
print_info "准备部署参数..."
BICEP_PARAMS="{
    \"appName\": {\"value\": \"$APP_NAME\"},
    \"location\": {\"value\": \"$LOCATION\"},
    \"environmentType\": {\"value\": \"$ENVIRONMENT_TYPE\"},
    \"containerImage\": {\"value\": \"$ACR_SERVER/$IMAGE_NAME:latest\"},
    \"acrServer\": {\"value\": \"$ACR_SERVER\"},
    \"acrUsername\": {\"value\": \"$ACR_USERNAME\"},
    \"acrPassword\": {\"value\": \"$ACR_PASSWORD\"},
    \"flaskSecretKey\": {\"value\": \"$FLASK_SECRET_KEY\"}
}"

# 部署Container Apps
print_info "🚀 部署Azure Container Apps..."
DEPLOYMENT_OUTPUT=$(az deployment group create \
    --resource-group $RESOURCE_GROUP \
    --template-file azure/bicep/main.bicep \
    --parameters "$BICEP_PARAMS" \
    --query properties.outputs \
    -o json)

if [ $? -eq 0 ]; then
    APP_URL=$(echo $DEPLOYMENT_OUTPUT | jq -r '.appUrl.value')
    APP_NAME_OUTPUT=$(echo $DEPLOYMENT_OUTPUT | jq -r '.appName.value')
    
    print_success "🎉 部署成功完成!"
    echo ""
    print_info "=== 🌟 部署信息 ==="
    echo "🌐 应用URL: $APP_URL"
    echo "📱 应用名称: $APP_NAME_OUTPUT"  
    echo "📦 资源组: $RESOURCE_GROUP"
    echo "🐳 容器注册表: $ACR_SERVER"
    echo ""
    print_info "✨ 您可以使用以下命令管理应用:"
    echo "  📊 查看日志: az containerapp logs show -n $APP_NAME_OUTPUT -g $RESOURCE_GROUP --follow"
    echo "  📈 查看状态: az containerapp show -n $APP_NAME_OUTPUT -g $RESOURCE_GROUP"
    echo "  🔄 更新应用: 重新运行此脚本"
    echo ""
    print_success "🎊 请访问您的应用: $APP_URL"
else
    print_error "部署失败，请检查错误信息"
    exit 1
fi

print_info "🏁 云端构建部署脚本执行完成!"
print_info "💡 提示: 应用首次启动可能需要1-2分钟，请稍后访问"
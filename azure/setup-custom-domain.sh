#!/bin/bash

# Azure Container Apps 自定义域名配置脚本
# 使用方法: chmod +x setup-custom-domain.sh && ./setup-custom-domain.sh

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_info() { echo -e "${BLUE}ℹ️  $1${NC}"; }
print_success() { echo -e "${GREEN}✅ $1${NC}"; }
print_warning() { echo -e "${YELLOW}⚠️  $1${NC}"; }
print_error() { echo -e "${RED}❌ $1${NC}"; }

# 配置变量
DOMAIN_NAME="www.turabiancheck.com"  # 您的域名
RESOURCE_GROUP="turabian-checker-rg"
APP_NAME="turabian-checker"

print_info "=== Azure Container Apps 自定义域名配置 ==="
echo "域名: $DOMAIN_NAME"
echo "资源组: $RESOURCE_GROUP"
echo "应用名称: $APP_NAME"
echo ""

# 检查Azure CLI和登录状态
if ! command -v az &> /dev/null; then
    print_error "需要安装Azure CLI"
    exit 1
fi

if ! az account show &> /dev/null; then
    print_warning "需要登录Azure"
    az login
fi

print_success "Azure CLI 已就绪"

# 获取Container App信息
print_info "获取Container App信息..."
APP_INFO=$(az containerapp show \
    --name $APP_NAME \
    --resource-group $RESOURCE_GROUP \
    --query "{fqdn: properties.configuration.ingress.fqdn, id: id}" \
    -o json)

APP_FQDN=$(echo $APP_INFO | jq -r '.fqdn')
APP_ID=$(echo $APP_INFO | jq -r '.id')

print_success "当前应用URL: https://$APP_FQDN"

# 步骤1: 添加自定义域名（不使用托管证书）
print_info "步骤1: 添加自定义域名..."
print_warning "确保您已经将 $DOMAIN_NAME 的DNS记录设置为CNAME指向: $APP_FQDN"
read -p "DNS记录是否已设置完成? (y/N): " -n 1 -r
echo

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    print_error "请先设置DNS记录，然后重新运行此脚本"
    echo ""
    print_info "DNS设置说明:"
    echo "  记录类型: CNAME"
    echo "  主机名/名称: www"
    echo "  值/目标: $APP_FQDN"
    echo "  TTL: 300 (或默认值)"
    exit 1
fi

# 添加域名绑定
print_info "正在添加域名绑定..."
az containerapp hostname add \
    --hostname $DOMAIN_NAME \
    --resource-group $RESOURCE_GROUP \
    --name $APP_NAME

if [ $? -eq 0 ]; then
    print_success "域名绑定添加成功"
else
    print_error "域名绑定添加失败，请检查DNS设置"
    exit 1
fi

# 步骤2: 绑定托管证书（自动SSL）
print_info "步骤2: 配置SSL证书..."
az containerapp hostname bind \
    --hostname $DOMAIN_NAME \
    --resource-group $RESOURCE_GROUP \
    --name $APP_NAME \
    --environment $(az containerapp show --name $APP_NAME --resource-group $RESOURCE_GROUP --query "properties.environmentId" -o tsv | cut -d'/' -f9)

if [ $? -eq 0 ]; then
    print_success "SSL证书配置成功"
else
    print_warning "SSL证书配置可能需要时间生效，请稍后重试"
fi

# 验证配置
print_info "验证域名配置..."
sleep 10  # 等待配置生效

HOSTNAME_STATUS=$(az containerapp hostname list \
    --resource-group $RESOURCE_GROUP \
    --name $APP_NAME \
    --query "[?name=='$DOMAIN_NAME'].{name:name,bindingType:bindingType,certificateId:certificateId}" \
    -o json)

print_success "域名配置完成!"
echo ""
print_info "=== 配置结果 ==="
echo "$HOSTNAME_STATUS" | jq .
echo ""
print_success "🎉 您的网站现在可以通过以下地址访问:"
echo "🌐 https://$DOMAIN_NAME"
echo "🌐 https://$APP_FQDN (备用地址)"
echo ""
print_info "💡 提示:"
echo "  - SSL证书可能需要几分钟时间生效"
echo "  - DNS传播可能需要最多48小时"
echo "  - 如遇问题，请检查域名DNS设置"

# 测试域名连通性
print_info "测试域名连通性..."
if curl -f -s "https://$DOMAIN_NAME" > /dev/null; then
    print_success "✅ 域名访问正常"
else
    print_warning "⏳ 域名可能还在传播中，请稍后重试"
fi

print_success "🏁 自定义域名配置完成!"
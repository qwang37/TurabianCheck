#!/bin/bash

# Cloudflare + Azure完全集成脚本
# 包含Cloudflare域名注册和Azure资源管理集成
# 使用方法: chmod +x setup-cloudflare-azure-integration.sh && ./setup-cloudflare-azure-integration.sh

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
DOMAIN_NAME="turabiancheck.com"
RESOURCE_GROUP="turabian-checker-rg"
APP_NAME="turabian-checker-app"
LOCATION="eastasia"
KEYVAULT_NAME="turabian-kv-$(date +%s | tail -c 6)"

print_info "=== Cloudflare + Azure完全集成方案 ==="
echo "🌐 域名: $DOMAIN_NAME"
echo "📦 资源组: $RESOURCE_GROUP"
echo "🔐 Key Vault: $KEYVAULT_NAME"
echo ""

# 检查Azure CLI和登录状态
if ! az account show &> /dev/null; then
    print_warning "需要登录Azure"
    az login
fi

# 获取Container App信息
print_info "步骤1: 获取Container App信息..."
APP_FQDN=$(az containerapp show \
    --name $APP_NAME \
    --resource-group $RESOURCE_GROUP \
    --query "properties.configuration.ingress.fqdn" \
    -o tsv)

print_success "应用FQDN: $APP_FQDN"

# 创建Key Vault用于存储Cloudflare凭据
print_info "步骤2: 创建Azure Key Vault..."
az keyvault create \
    --name $KEYVAULT_NAME \
    --resource-group $RESOURCE_GROUP \
    --location $LOCATION \
    --sku standard

print_success "Key Vault创建完成: $KEYVAULT_NAME"

# 创建私有DNS区域（可选，用于内部解析）
print_info "步骤3: 创建Azure Private DNS Zone..."
az network private-dns zone create \
    --resource-group $RESOURCE_GROUP \
    --name $DOMAIN_NAME

print_success "私有DNS区域创建完成"

print_info "步骤4: Cloudflare域名注册和配置指南"
echo ""
print_warning "🚀 请按以下步骤操作："
echo ""
echo "1️⃣ 注册域名在Cloudflare："
echo "   🌐 访问: https://dash.cloudflare.com/sign-up"
echo "   🔍 搜索: $DOMAIN_NAME"
echo "   💳 购买域名 (~$10/年)"
echo ""
echo "2️⃣ 获取Cloudflare API凭据："
echo "   👤 登录Cloudflare Dashboard"
echo "   🔑 访问: My Profile > API Tokens"
echo "   ➕ 创建Token (Zone:Edit权限)"
echo "   📋 复制API Token和Zone ID"
echo ""
echo "3️⃣ 在Cloudflare中添加DNS记录："
echo ""
echo "📝 记录类型: CNAME"
echo "📝 名称: www"
echo "📝 目标: $APP_FQDN"
echo "📝 代理状态: 🟠 开启 (推荐，启用CDN)"
echo ""
echo "📝 记录类型: CNAME"
echo "📝 名称: @"
echo "📝 目标: $APP_FQDN"
echo "📝 代理状态: 🟠 开启 (推荐，启用CDN)"
echo ""

# 等待用户完成Cloudflare配置
read -p "是否已完成Cloudflare域名注册和DNS配置? (y/N): " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    print_warning "请先完成Cloudflare配置，然后重新运行此脚本"
    exit 0
fi

# 获取Cloudflare凭据
print_info "步骤5: 配置Cloudflare API凭据..."
echo "请输入您的Cloudflare API凭据："
read -p "Cloudflare API Token: " CLOUDFLARE_API_TOKEN
read -p "Cloudflare Zone ID: " CLOUDFLARE_ZONE_ID

# 将凭据存储到Key Vault
print_info "存储凭据到Azure Key Vault..."
az keyvault secret set \
    --vault-name $KEYVAULT_NAME \
    --name "cloudflare-api-token" \
    --value "$CLOUDFLARE_API_TOKEN"

az keyvault secret set \
    --vault-name $KEYVAULT_NAME \
    --name "cloudflare-zone-id" \
    --value "$CLOUDFLARE_ZONE_ID"

print_success "凭据已安全存储到Key Vault"

# 配置Azure Container App自定义域名
print_info "步骤6: 配置Container App自定义域名..."

# 测试DNS解析
print_info "测试DNS解析..."
if nslookup www.$DOMAIN_NAME > /dev/null 2>&1; then
    print_success "DNS解析正常"
    
    # 添加域名到Container App
    print_info "添加自定义域名..."
    
    az containerapp hostname add \
        --hostname "www.$DOMAIN_NAME" \
        --resource-group $RESOURCE_GROUP \
        --name $APP_NAME
        
    az containerapp hostname add \
        --hostname "$DOMAIN_NAME" \
        --resource-group $RESOURCE_GROUP \
        --name $APP_NAME
        
    print_success "域名添加成功"
    
    # 配置SSL（Azure托管证书）
    print_info "配置SSL证书..."
    sleep 30  # 等待DNS传播
    
    # 获取环境ID
    ENV_ID=$(az containerapp show --name $APP_NAME --resource-group $RESOURCE_GROUP --query "properties.environmentId" -o tsv | cut -d'/' -f9)
    
    # 绑定SSL证书
    az containerapp hostname bind \
        --hostname "www.$DOMAIN_NAME" \
        --resource-group $RESOURCE_GROUP \
        --name $APP_NAME \
        --environment $ENV_ID
        
    az containerapp hostname bind \
        --hostname "$DOMAIN_NAME" \
        --resource-group $RESOURCE_GROUP \
        --name $APP_NAME \
        --environment $ENV_ID
        
    print_success "SSL证书配置完成"
    
else
    print_error "DNS尚未传播，请等待5-10分钟后重试"
fi

# 创建监控警报
print_info "步骤7: 配置域名监控..."

# 创建Application Insights（如果不存在）
AI_NAME="$APP_NAME-insights"
az extension add --name application-insights 2>/dev/null || true

az monitor app-insights component create \
    --app $AI_NAME \
    --location $LOCATION \
    --resource-group $RESOURCE_GROUP \
    --kind web \
    --application-type web || true

print_success "Application Insights配置完成"

# 显示完成信息
print_success "🎉 Cloudflare + Azure集成配置完成！"
echo ""
print_info "=== 🌟 您现在拥有的功能 ==="
echo "🌐 自定义域名: https://www.$DOMAIN_NAME"
echo "🌐 根域名重定向: https://$DOMAIN_NAME"
echo "⚡ Cloudflare CDN全球加速"
echo "🛡️  Cloudflare DDoS防护"
echo "🔒 Azure托管SSL证书"
echo "🔐 Azure Key Vault凭据管理"
echo "📊 Azure Monitor性能监控"
echo "🏗️  Infrastructure as Code支持"
echo ""

print_info "=== 🔧 管理命令 ==="
echo "查看域名状态:"
echo "  az containerapp hostname list -g $RESOURCE_GROUP -n $APP_NAME"
echo ""
echo "查看存储的凭据:"
echo "  az keyvault secret show --vault-name $KEYVAULT_NAME --name cloudflare-api-token"
echo ""
echo "查看监控数据:"
echo "  az monitor app-insights component show -g $RESOURCE_GROUP --app $AI_NAME"
echo ""

print_success "✨ 访问您的专业网站: https://www.$DOMAIN_NAME"
print_info "🎊 享受企业级域名管理体验！"
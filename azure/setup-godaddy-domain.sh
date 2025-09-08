#!/bin/bash

# GoDaddy域名注册 + Azure集成脚本
# 国际知名域名注册商，全球通用
# 使用方法: chmod +x setup-godaddy-domain.sh && ./setup-godaddy-domain.sh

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

print_info "=== GoDaddy域名注册 + Azure集成方案 ==="
echo "🌐 域名: $DOMAIN_NAME"
echo "📦 资源组: $RESOURCE_GROUP"
echo "🌍 服务商: GoDaddy（全球最大域名注册商）"
echo ""

# 获取Container App信息
print_info "步骤1: 获取Azure应用信息..."
APP_FQDN=$(az containerapp show \
    --name $APP_NAME \
    --resource-group $RESOURCE_GROUP \
    --query "properties.configuration.ingress.fqdn" \
    -o tsv)

print_success "应用FQDN: $APP_FQDN"
echo ""

print_info "步骤2: GoDaddy域名注册指南"
print_warning "🚀 请按以下步骤操作："
echo ""
echo "1️⃣ 访问GoDaddy购买域名："
echo "   🌐 访问: https://www.godaddy.com"
echo "   🔍 搜索域名: $DOMAIN_NAME"
echo "   💳 加入购物车并支付（约$15-20/年）"
echo "   ✅ 支持信用卡、PayPal支付"
echo "   🛡️  包含免费隐私保护（WHOIS隐私）"
echo ""
echo "2️⃣ 配置DNS管理："
echo "   👤 登录GoDaddy账户"
echo "   🔧 进入 'My Products' > '域名' > 'DNS'"
echo "   ➕ 添加以下记录："
echo ""
echo "📝 记录类型: CNAME"
echo "📝 主机: www"
echo "📝 指向: $APP_FQDN"
echo "📝 TTL: 1 Hour"
echo ""
echo "📝 记录类型: CNAME"
echo "📝 主机: @"
echo "📝 指向: $APP_FQDN"
echo "📝 TTL: 1 Hour"
echo ""

print_info "步骤3: 配置Azure自定义域名"
print_warning "DNS配置完成后，运行以下命令："
echo ""
echo "# 添加www域名"
echo "az containerapp hostname add \\"
echo "    --hostname \"www.$DOMAIN_NAME\" \\"
echo "    --resource-group $RESOURCE_GROUP \\"
echo "    --name $APP_NAME"
echo ""
echo "# 添加根域名"
echo "az containerapp hostname add \\"
echo "    --hostname \"$DOMAIN_NAME\" \\"
echo "    --resource-group $RESOURCE_GROUP \\"
echo "    --name $APP_NAME"
echo ""

print_info "步骤4: SSL证书配置"
echo "# 为www域名配置SSL"
echo "az containerapp hostname bind \\"
echo "    --hostname \"www.$DOMAIN_NAME\" \\"
echo "    --resource-group $RESOURCE_GROUP \\"
echo "    --name $APP_NAME"
echo ""
echo "# 为根域名配置SSL"
echo "az containerapp hostname bind \\"
echo "    --hostname \"$DOMAIN_NAME\" \\"
echo "    --resource-group $RESOURCE_GROUP \\"
echo "    --name $APP_NAME"
echo ""

print_success "🎯 完成后您将拥有："
echo "🌐 https://www.$DOMAIN_NAME - 主站点"
echo "🌐 https://$DOMAIN_NAME - 根域名重定向"
echo "🔒 Azure托管SSL证书"
echo "🌍 全球CDN优化访问"
echo "🛡️  免费WHOIS隐私保护"
echo ""

print_info "💡 GoDaddy域名优势："
echo "   • 全球最大的域名注册商"
echo "   • 24/7客服支持"
echo "   • 免费隐私保护"
echo "   • 简单易用的控制面板"
echo "   • 支持多种付款方式"
echo ""

# 询问是否要继续等待用户完成GoDaddy注册
read -p "是否已经在GoDaddy完成域名注册和DNS配置? (y/N): " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_info "开始配置Azure自定义域名..."
    
    # 测试DNS解析
    print_info "测试DNS解析..."
    if nslookup www.$DOMAIN_NAME > /dev/null 2>&1; then
        print_success "DNS解析正常"
        
        # 添加域名到Container App
        print_info "添加自定义域名到Container App..."
        
        az containerapp hostname add \
            --hostname "www.$DOMAIN_NAME" \
            --resource-group $RESOURCE_GROUP \
            --name $APP_NAME
            
        az containerapp hostname add \
            --hostname "$DOMAIN_NAME" \
            --resource-group $RESOURCE_GROUP \
            --name $APP_NAME
            
        print_success "域名添加成功"
        
        # 配置SSL
        print_info "配置SSL证书..."
        sleep 30  # 等待DNS传播
        
        # 获取环境ID
        ENV_ID=$(az containerapp show --name $APP_NAME --resource-group $RESOURCE_GROUP --query "properties.environmentId" -o tsv | cut -d'/' -f9)
        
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
            
        print_success "🎉 域名配置完成！"
        echo ""
        print_success "✨ 您的网站现在可以通过以下地址访问:"
        echo "🌐 https://www.$DOMAIN_NAME"
        echo "🌐 https://$DOMAIN_NAME"
        
    else
        print_error "DNS尚未传播，请等待5-10分钟后重试"
        print_info "或者检查DNS配置是否正确"
    fi
else
    print_info "请先完成GoDaddy域名注册和DNS配置，然后重新运行此脚本"
fi

print_success "🏁 GoDaddy域名配置指南完成!"
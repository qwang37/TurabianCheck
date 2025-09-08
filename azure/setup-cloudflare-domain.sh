#!/bin/bash

# Cloudflare域名注册 + Azure集成脚本
# 此脚本为指导步骤，需要手动在Cloudflare完成域名注册
# 使用方法: chmod +x setup-cloudflare-domain.sh && ./setup-cloudflare-domain.sh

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
APP_NAME="turabian-checker"

print_info "=== Cloudflare域名注册 + Azure集成指南 ==="
echo ""

# 获取Container App信息
print_info "步骤1: 获取Azure应用信息..."
APP_FQDN=$(az containerapp show \
    --name $APP_NAME \
    --resource-group $RESOURCE_GROUP \
    --query "properties.configuration.ingress.fqdn" \
    -o tsv)

print_success "应用FQDN: $APP_FQDN"
print_success "目标IP地址已获取"
echo ""

print_info "步骤2: Cloudflare域名注册指南"
print_warning "请按以下步骤操作："
echo ""
echo "🌐 访问 Cloudflare: https://dash.cloudflare.com"
echo "👤 注册/登录您的账户"
echo "🛒 导航到 'Domain Registration'"
echo "🔍 搜索域名: $DOMAIN_NAME"
echo "💳 完成购买（约$10/年）"
echo ""

print_info "步骤3: DNS配置（域名注册后）"
echo "在Cloudflare Dashboard中添加以下DNS记录："
echo ""
echo "📝 记录 1 - www子域名:"
echo "   类型: CNAME"
echo "   名称: www"  
echo "   目标: $APP_FQDN"
echo "   TTL: Auto"
echo "   Proxy: 🟠 开启（推荐，提供CDN加速）"
echo ""
echo "📝 记录 2 - 根域名:"
echo "   类型: CNAME"
echo "   名称: @"
echo "   目标: $APP_FQDN"  
echo "   TTL: Auto"
echo "   Proxy: 🟠 开启（推荐，提供CDN加速）"
echo ""

print_info "步骤4: 配置Azure Container App自定义域名"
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

print_info "步骤5: SSL证书配置"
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
echo "⚡ Cloudflare CDN全球加速"
echo "🔒 免费SSL证书"
echo "📊 高级DNS管理"
echo "🛡️  DDoS防护"
echo ""

print_info "💡 Cloudflare优势："
echo "   • 全球最快的DNS (1.1.1.1)"
echo "   • 免费CDN和缓存"
echo "   • 自动SSL证书"
echo "   • 网站分析工具"
echo "   • DDoS攻击防护"
echo ""

# 询问是否要继续等待用户完成Cloudflare注册
read -p "是否已经在Cloudflare完成域名注册和DNS配置? (y/N): " -n 1 -r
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
    fi
else
    print_info "请先完成Cloudflare域名注册和DNS配置，然后重新运行此脚本"
fi

print_success "🏁 Cloudflare域名配置指南完成!"
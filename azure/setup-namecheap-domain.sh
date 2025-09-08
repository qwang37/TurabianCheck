#!/bin/bash

# Namecheap域名注册 + Azure集成脚本
# 此脚本为指导步骤，需要手动在Namecheap完成域名注册
# 使用方法: chmod +x setup-namecheap-domain.sh && ./setup-namecheap-domain.sh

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

print_info "=== Namecheap域名注册 + Azure集成指南 ==="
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

print_info "步骤2: Namecheap域名注册指南"
print_warning "请按以下步骤操作："
echo ""
echo "🌐 访问 Namecheap: https://www.namecheap.com"
echo "🔍 搜索域名: $DOMAIN_NAME"
echo "💳 添加到购物车并完成购买（约$12-15/年）"
echo "✅ 包含免费隐私保护"
echo ""

print_info "步骤3: DNS配置（域名注册后）"
echo "在Namecheap控制面板中："
echo ""
echo "1️⃣ 登录Namecheap账户"
echo "2️⃣ 进入 'Domain List'"
echo "3️⃣ 点击 'Manage' 按钮"
echo "4️⃣ 选择 'Advanced DNS' 标签"
echo "5️⃣ 添加以下记录:"
echo ""
echo "📝 记录 1 - www子域名:"
echo "   Type: CNAME Record"
echo "   Host: www"
echo "   Value: $APP_FQDN"
echo "   TTL: Automatic"
echo ""
echo "📝 记录 2 - 根域名:"
echo "   Type: CNAME Record"
echo "   Host: @"
echo "   Value: $APP_FQDN"
echo "   TTL: Automatic"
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
echo "🔒 Azure托管SSL证书"
echo "🛡️  免费隐私保护"
echo ""

print_info "💡 Namecheap优势："
echo "   • 价格实惠（$12-15/年）"
echo "   • 免费隐私保护"
echo "   • 简单易用的控制面板"
echo "   • 24/7客服支持"
echo "   • 支持支付宝付款"
echo ""

# 询问是否要继续等待用户完成Namecheap注册
read -p "是否已经在Namecheap完成域名注册和DNS配置? (y/N): " -n 1 -r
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
    print_info "请先完成Namecheap域名注册和DNS配置，然后重新运行此脚本"
fi

print_success "🏁 Namecheap域名配置指南完成!"
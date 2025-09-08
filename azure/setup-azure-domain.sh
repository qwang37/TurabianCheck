#!/bin/bash

# Azure域名统一管理脚本 - 注册域名并配置DNS
# 使用Azure App Service Domain + Azure DNS
# 使用方法: chmod +x setup-azure-domain.sh && ./setup-azure-domain.sh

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
DOMAIN_NAME="turabiancheck.com"  # 根域名，不带www
RESOURCE_GROUP="turabian-checker-rg"
APP_NAME="turabian-checker"
DNS_ZONE_NAME=$DOMAIN_NAME

print_info "=== Azure统一域名管理配置 ==="
echo "域名: $DOMAIN_NAME"
echo "DNS区域: $DNS_ZONE_NAME"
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

# 步骤1: 域名可用性检查
print_info "步骤1: 检查域名可用性..."
DOMAIN_AVAILABILITY=$(az appservice domain show-availability \
    --name $DOMAIN_NAME \
    --query available -o tsv)

if [ "$DOMAIN_AVAILABILITY" = "true" ]; then
    print_success "域名 $DOMAIN_NAME 可以注册"
    
    # 询问用户是否要注册域名
    print_warning "注册域名大约需要 $12-15/年"
    read -p "是否要注册域名 $DOMAIN_NAME? (y/N): " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_info "开始注册域名..."
        
        # 注册域名（需要用户确认联系信息）
        print_warning "域名注册需要提供联系信息，请按提示填写"
        az appservice domain create \
            --resource-group $RESOURCE_GROUP \
            --hostname $DOMAIN_NAME \
            --contact-info @domain-contact.json \
            --accept-terms
            
        if [ $? -eq 0 ]; then
            print_success "域名注册成功！"
        else
            print_error "域名注册失败，请检查联系信息"
            exit 1
        fi
    else
        print_info "跳过域名注册，假设您已有域名"
    fi
else
    print_warning "域名 $DOMAIN_NAME 不可用，请选择其他域名"
    print_info "建议尝试: turabiancheck.net, turabiancheck.org"
fi

# 步骤2: 创建Azure DNS区域
print_info "步骤2: 创建Azure DNS区域..."
az network dns zone create \
    --resource-group $RESOURCE_GROUP \
    --name $DNS_ZONE_NAME

print_success "DNS区域创建成功"

# 获取DNS名称服务器
print_info "获取DNS名称服务器..."
NAME_SERVERS=$(az network dns zone show \
    --resource-group $RESOURCE_GROUP \
    --name $DNS_ZONE_NAME \
    --query nameServers \
    -o tsv | tr '\n' ' ')

print_success "DNS名称服务器: $NAME_SERVERS"

# 步骤3: 获取Container App信息
print_info "步骤3: 获取Container App信息..."
APP_FQDN=$(az containerapp show \
    --name $APP_NAME \
    --resource-group $RESOURCE_GROUP \
    --query "properties.configuration.ingress.fqdn" \
    -o tsv)

print_success "应用FQDN: $APP_FQDN"

# 步骤4: 创建DNS记录
print_info "步骤4: 创建DNS记录..."

# 创建www CNAME记录指向Container App
az network dns record-set cname create \
    --resource-group $RESOURCE_GROUP \
    --zone-name $DNS_ZONE_NAME \
    --name "www"

az network dns record-set cname set-record \
    --resource-group $RESOURCE_GROUP \
    --zone-name $DNS_ZONE_NAME \
    --record-set-name "www" \
    --cname $APP_FQDN

# 创建根域名A记录（可选，指向相同的IP）
print_info "创建根域名重定向记录..."
az network dns record-set cname create \
    --resource-group $RESOURCE_GROUP \
    --zone-name $DNS_ZONE_NAME \
    --name "@"

az network dns record-set cname set-record \
    --resource-group $RESOURCE_GROUP \
    --zone-name $DNS_ZONE_NAME \
    --record-set-name "@" \
    --cname $APP_FQDN

print_success "DNS记录创建完成"

# 步骤5: 配置Container App自定义域名
print_info "步骤5: 配置Container App自定义域名..."

# 等待DNS传播
print_info "等待DNS记录传播（30秒）..."
sleep 30

# 添加www域名
az containerapp hostname add \
    --hostname "www.$DOMAIN_NAME" \
    --resource-group $RESOURCE_GROUP \
    --name $APP_NAME

# 添加根域名
az containerapp hostname add \
    --hostname $DOMAIN_NAME \
    --resource-group $RESOURCE_GROUP \
    --name $APP_NAME

print_success "域名绑定完成"

# 步骤6: 配置SSL证书
print_info "步骤6: 配置SSL证书..."

# 为www域名配置SSL
az containerapp hostname bind \
    --hostname "www.$DOMAIN_NAME" \
    --resource-group $RESOURCE_GROUP \
    --name $APP_NAME \
    --environment $(az containerapp show --name $APP_NAME --resource-group $RESOURCE_GROUP --query "properties.environmentId" -o tsv | cut -d'/' -f9)

# 为根域名配置SSL
az containerapp hostname bind \
    --hostname $DOMAIN_NAME \
    --resource-group $RESOURCE_GROUP \
    --name $APP_NAME \
    --environment $(az containerapp show --name $APP_NAME --resource-group $RESOURCE_GROUP --query "properties.environmentId" -o tsv | cut -d'/' -f9)

print_success "SSL证书配置完成"

# 显示结果
print_success "🎉 Azure统一域名管理配置完成！"
echo ""
print_info "=== 配置结果 ==="
echo "🌐 主域名: https://www.$DOMAIN_NAME"
echo "🌐 根域名: https://$DOMAIN_NAME"
echo "🔐 SSL证书: 自动管理"
echo "📊 DNS管理: Azure DNS"
echo ""
print_info "🔧 管理命令:"
echo "  查看DNS记录: az network dns record-set list -g $RESOURCE_GROUP -z $DNS_ZONE_NAME"
echo "  查看域名状态: az appservice domain list -g $RESOURCE_GROUP"
echo "  查看SSL证书: az containerapp hostname list -g $RESOURCE_GROUP -n $APP_NAME"
echo ""
print_success "✨ 您的网站现在可以通过专业域名访问！"
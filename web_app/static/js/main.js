/**
 * Turabian格式校验系统 - 主JavaScript文件
 */

class TurabianChecker {
    constructor() {
        this.sessionId = null;
        this.currentErrors = {
            global: [],
            local: []
        };
        this.currentTooltip = null;
        this.isProcessing = false;
        
        this.initializeEventListeners();
        this.initializeTooltips();
    }

    /**
     * 初始化事件监听器
     */
    initializeEventListeners() {
        // 文件输入变化
        const fileInput = document.getElementById('file-input');
        fileInput.addEventListener('change', (e) => this.handleFileSelect(e));

        // 拖拽上传
        const uploadArea = document.getElementById('upload-area');
        const uploadZone = uploadArea.querySelector('.upload-zone');
        
        uploadArea.addEventListener('dragover', (e) => this.handleDragOver(e));
        uploadArea.addEventListener('dragleave', (e) => this.handleDragLeave(e));
        uploadArea.addEventListener('drop', (e) => this.handleFileDrop(e));
        
        if (uploadZone) {
            uploadZone.addEventListener('dragover', (e) => this.handleDragOver(e));
            uploadZone.addEventListener('dragleave', (e) => this.handleDragLeave(e));
            uploadZone.addEventListener('drop', (e) => this.handleFileDrop(e));
            uploadZone.addEventListener('click', () => fileInput.click());
        }

        // 清除文档
        document.getElementById('clear-document').addEventListener('click', () => {
            this.clearDocument();
        });

        // 下载报告
        document.getElementById('download-report').addEventListener('click', () => {
            this.downloadReport();
        });

        // 文档内容鼠标事件
        document.addEventListener('mouseover', (e) => this.handleMouseOver(e));
        document.addEventListener('mouseout', (e) => this.handleMouseOut(e));
    }

    /**
     * 初始化工具提示
     */
    initializeTooltips() {
        // 使用Bootstrap tooltip
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }

    /**
     * 处理文件选择
     */
    handleFileSelect(event) {
        const file = event.target.files[0];
        if (file) {
            this.uploadFile(file);
        }
    }

    /**
     * 处理拖拽悬停
     */
    handleDragOver(event) {
        event.preventDefault();
        event.stopPropagation();
        const uploadZone = document.querySelector('.upload-zone');
        if (uploadZone) {
            uploadZone.classList.add('dragover');
        }
    }

    /**
     * 处理拖拽离开
     */
    handleDragLeave(event) {
        event.preventDefault();
        event.stopPropagation();
        const uploadZone = document.querySelector('.upload-zone');
        if (uploadZone) {
            uploadZone.classList.remove('dragover');
        }
    }

    /**
     * 处理文件拖拽放下
     */
    handleFileDrop(event) {
        event.preventDefault();
        event.stopPropagation();
        
        const uploadZone = document.querySelector('.upload-zone');
        if (uploadZone) {
            uploadZone.classList.remove('dragover');
        }
        
        const files = event.dataTransfer.files;
        if (files.length > 0) {
            this.uploadFile(files[0]);
        }
    }

    /**
     * 上传文件
     */
    async uploadFile(file) {
        if (this.isProcessing) {
            return;
        }

        // 验证文件类型
        const allowedTypes = ['application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/msword'];
        if (!allowedTypes.includes(file.type) && !file.name.match(/\.(docx|doc)$/i)) {
            this.showNotification('错误', '请上传.docx或.doc格式的Word文件', 'error');
            return;
        }

        // 验证文件大小 (16MB)
        if (file.size > 16 * 1024 * 1024) {
            this.showNotification('错误', '文件过大，请上传小于16MB的文件', 'error');
            return;
        }

        this.isProcessing = true;
        this.showLoading('正在上传文件...');
        this.updateStatus('上传中...');

        try {
            // 上传文件
            const formData = new FormData();
            formData.append('file', file);

            const uploadResponse = await fetch('/upload', {
                method: 'POST',
                body: formData
            });

            const uploadResult = await uploadResponse.json();

            if (!uploadResult.success) {
                throw new Error(uploadResult.error || '上传失败');
            }

            this.sessionId = uploadResult.session_id;
            this.showNotification('成功', '文件上传成功', 'success');

            // 转换文档为HTML
            await this.convertDocument(uploadResult.filename);

        } catch (error) {
            console.error('Upload error:', error);
            this.showNotification('错误', `上传失败: ${error.message}`, 'error');
            this.hideLoading();
            this.updateStatus('准备就绪');
        } finally {
            this.isProcessing = false;
        }
    }

    /**
     * 转换文档为HTML
     */
    async convertDocument(filename) {
        this.showLoading('正在转换文档...');
        this.updateStatus('转换中...');

        try {
            const convertResponse = await fetch(`/convert/${this.sessionId}`);
            const convertResult = await convertResponse.json();

            if (!convertResult.success) {
                throw new Error(convertResult.error || '文档转换失败');
            }

            // 显示文档内容
            this.displayDocument(filename, convertResult.html_content);

            // 开始校验
            await this.validateDocument();

        } catch (error) {
            console.error('Convert error:', error);
            this.showNotification('错误', `文档转换失败: ${error.message}`, 'error');
            this.hideLoading();
            this.updateStatus('准备就绪');
        }
    }

    /**
     * 显示文档内容
     */
    displayDocument(filename, htmlContent) {
        // 隐藏上传区域
        document.getElementById('upload-area').style.display = 'none';
        
        // 显示文档内容区域
        const documentContent = document.getElementById('document-content');
        documentContent.style.display = 'block';

        // 设置文档标题和信息
        document.getElementById('document-title').textContent = filename;
        document.getElementById('document-info').textContent = '正在校验格式...';

        // 插入HTML内容
        const documentHtml = document.getElementById('document-html');
        documentHtml.innerHTML = htmlContent;

        this.showNotification('成功', '文档加载完成', 'success');
    }

    /**
     * 校验文档
     */
    async validateDocument() {
        this.showLoading('正在校验格式...');
        this.updateStatus('校验中...');

        try {
            const validateResponse = await fetch(`/validate/${this.sessionId}`);
            const validateResult = await validateResponse.json();

            if (!validateResult.success) {
                throw new Error(validateResult.error || '校验失败');
            }

            // 处理校验结果
            this.processValidationResults(validateResult);

        } catch (error) {
            console.error('Validation error:', error);
            this.showNotification('错误', `校验失败: ${error.message}`, 'error');
        } finally {
            this.hideLoading();
            this.updateStatus('校验完成');
        }
    }

    /**
     * 处理校验结果
     */
    processValidationResults(results) {
        this.currentErrors.global = results.global_issues || [];
        this.currentErrors.local = results.local_issues || [];

        // 更新文档信息
        const docInfo = document.getElementById('document-info');
        if (results.is_compliant) {
            docInfo.innerHTML = '<i class="fas fa-check-circle text-success"></i> 文档格式符合规范';
        } else {
            docInfo.innerHTML = `<i class="fas fa-exclamation-triangle text-warning"></i> 发现 ${results.total_issues} 个问题`;
        }

        // 显示全局错误
        this.displayGlobalErrors(results.global_issues);

        // 显示统计信息
        this.displayErrorStats(results);

        // 为文档段落添加错误标记
        this.markDocumentErrors(results.local_issues);

        // 显示成功或警告通知
        if (results.is_compliant) {
            this.showNotification('恭喜', '文档格式完全符合Turabian规范！', 'success');
        } else {
            this.showNotification('校验完成', `发现${results.total_issues}个格式问题，请查看详情`, 'warning');
        }
    }

    /**
     * 显示全局错误
     */
    displayGlobalErrors(errors) {
        const globalErrorList = document.getElementById('global-error-list');
        const globalErrorCount = document.getElementById('global-error-count');

        if (!errors || errors.length === 0) {
            globalErrorList.innerHTML = `
                <div class="no-errors text-center text-muted py-4">
                    <i class="fas fa-check-circle"></i>
                    <div>无全局问题</div>
                </div>
            `;
            globalErrorCount.textContent = '0 个问题';
            return;
        }

        globalErrorCount.textContent = `${errors.length} 个问题`;

        const errorHtml = errors.map(error => this.createErrorItemHtml(error)).join('');
        globalErrorList.innerHTML = errorHtml;

        // 添加点击事件
        globalErrorList.querySelectorAll('.error-item').forEach((item, index) => {
            item.addEventListener('click', () => {
                this.showErrorDetail(errors[index]);
            });
        });
    }

    /**
     * 显示错误统计
     */
    displayErrorStats(results) {
        const errorStats = document.getElementById('error-stats');
        errorStats.style.display = 'block';

        document.getElementById('error-count').textContent = results.error_count || 0;
        document.getElementById('warning-count').textContent = results.warning_count || 0;
        document.getElementById('info-count').textContent = results.info_count || 0;
        document.getElementById('total-count').textContent = results.total_issues || 0;
    }

    /**
     * 为文档标记错误
     */
    markDocumentErrors(localErrors) {
        if (!localErrors || localErrors.length === 0) {
            return;
        }

        localErrors.forEach(error => {
            if (error.paragraph_index) {
                const paragraph = document.querySelector(`[data-paragraph-index="${error.paragraph_index}"]`);
                if (paragraph) {
                    // 添加错误标记类
                    paragraph.classList.add(`highlight-${error.severity}`);
                    paragraph.dataset.errors = JSON.stringify([error]);
                }
            }
        });
    }

    /**
     * 处理鼠标悬停
     */
    handleMouseOver(event) {
        const element = event.target.closest('[data-errors]');
        if (element) {
            try {
                const errors = JSON.parse(element.dataset.errors);
                this.showLocalErrors(errors);
                this.showErrorTooltip(event, errors[0]);
            } catch (e) {
                console.error('Error parsing element errors:', e);
            }
        }
    }

    /**
     * 处理鼠标移出
     */
    handleMouseOut(event) {
        const element = event.target.closest('[data-errors]');
        if (!element || !event.relatedTarget || !element.contains(event.relatedTarget)) {
            this.hideErrorTooltip();
            this.clearLocalErrors();
        }
    }

    /**
     * 显示局部错误
     */
    showLocalErrors(errors) {
        const localErrorList = document.getElementById('local-error-list');
        const localErrorCount = document.getElementById('local-error-count');

        if (!errors || errors.length === 0) {
            localErrorList.innerHTML = `
                <div class="no-errors text-center text-muted py-4">
                    <i class="fas fa-mouse-pointer"></i>
                    <div>将鼠标移动到文档上<br>查看相关问题</div>
                </div>
            `;
            localErrorCount.textContent = '0 个问题';
            return;
        }

        localErrorCount.textContent = `${errors.length} 个问题`;

        const errorHtml = errors.map(error => this.createErrorItemHtml(error)).join('');
        localErrorList.innerHTML = errorHtml;

        // 添加点击事件
        localErrorList.querySelectorAll('.error-item').forEach((item, index) => {
            item.addEventListener('click', () => {
                this.showErrorDetail(errors[index]);
            });
        });
    }

    /**
     * 清除局部错误显示
     */
    clearLocalErrors() {
        const localErrorList = document.getElementById('local-error-list');
        const localErrorCount = document.getElementById('local-error-count');

        localErrorList.innerHTML = `
            <div class="no-errors text-center text-muted py-4">
                <i class="fas fa-mouse-pointer"></i>
                <div>将鼠标移动到文档上<br>查看相关问题</div>
            </div>
        `;
        localErrorCount.textContent = '0 个问题';
    }

    /**
     * 创建错误项HTML
     */
    createErrorItemHtml(error) {
        const severityClass = `severity-${error.severity}`;
        const severityIcon = {
            'error': 'fas fa-times-circle text-danger',
            'warning': 'fas fa-exclamation-triangle text-warning',
            'info': 'fas fa-info-circle text-info'
        }[error.severity] || 'fas fa-circle';

        return `
            <div class="error-item" data-error-id="${error.id}">
                <div class="error-title">
                    <i class="${severityIcon} me-2"></i>
                    ${this.escapeHtml(error.title)}
                </div>
                <div class="error-description">
                    ${this.escapeHtml(error.description || '')}
                </div>
                ${error.location ? `<div class="error-location">${this.escapeHtml(error.location)}</div>` : ''}
            </div>
        `;
    }

    /**
     * 显示错误工具提示
     */
    showErrorTooltip(event, error) {
        this.hideErrorTooltip();

        const tooltip = document.createElement('div');
        tooltip.className = 'error-tooltip';
        tooltip.innerHTML = `
            <div class="fw-bold">${this.escapeHtml(error.title)}</div>
            ${error.description ? `<div class="mt-1">${this.escapeHtml(error.description)}</div>` : ''}
            ${error.suggestion ? `<div class="mt-1 text-info">建议: ${this.escapeHtml(error.suggestion)}</div>` : ''}
        `;

        document.body.appendChild(tooltip);

        // 定位工具提示
        const rect = event.target.getBoundingClientRect();
        tooltip.style.left = (rect.left + window.scrollX) + 'px';
        tooltip.style.top = (rect.bottom + window.scrollY + 5) + 'px';

        this.currentTooltip = tooltip;

        // 自动隐藏工具提示
        setTimeout(() => {
            if (this.currentTooltip === tooltip) {
                this.hideErrorTooltip();
            }
        }, 5000);
    }

    /**
     * 隐藏错误工具提示
     */
    hideErrorTooltip() {
        if (this.currentTooltip) {
            this.currentTooltip.remove();
            this.currentTooltip = null;
        }
    }

    /**
     * 显示错误详情模态框
     */
    showErrorDetail(error) {
        const modal = new bootstrap.Modal(document.getElementById('error-detail-modal'));
        const title = document.getElementById('error-modal-title');
        const body = document.getElementById('error-modal-body');

        const severityIcon = {
            'error': '<i class="fas fa-times-circle text-danger"></i>',
            'warning': '<i class="fas fa-exclamation-triangle text-warning"></i>',
            'info': '<i class="fas fa-info-circle text-info"></i>'
        }[error.severity] || '<i class="fas fa-circle"></i>';

        title.innerHTML = `${severityIcon} ${this.escapeHtml(error.title)}`;

        body.innerHTML = `
            <div class="row">
                <div class="col-sm-3"><strong>类别:</strong></div>
                <div class="col-sm-9">${this.escapeHtml(error.category)}</div>
            </div>
            <div class="row mt-2">
                <div class="col-sm-3"><strong>严重程度:</strong></div>
                <div class="col-sm-9">
                    <span class="badge bg-${error.severity === 'error' ? 'danger' : error.severity === 'warning' ? 'warning' : 'info'}">
                        ${error.severity === 'error' ? '错误' : error.severity === 'warning' ? '警告' : '提示'}
                    </span>
                </div>
            </div>
            ${error.description ? `
                <div class="row mt-2">
                    <div class="col-sm-3"><strong>描述:</strong></div>
                    <div class="col-sm-9">${this.escapeHtml(error.description)}</div>
                </div>
            ` : ''}
            ${error.location ? `
                <div class="row mt-2">
                    <div class="col-sm-3"><strong>位置:</strong></div>
                    <div class="col-sm-9">${this.escapeHtml(error.location)}</div>
                </div>
            ` : ''}
            ${error.expected ? `
                <div class="row mt-2">
                    <div class="col-sm-3"><strong>期望:</strong></div>
                    <div class="col-sm-9">${this.escapeHtml(error.expected)}</div>
                </div>
            ` : ''}
            ${error.actual ? `
                <div class="row mt-2">
                    <div class="col-sm-3"><strong>实际:</strong></div>
                    <div class="col-sm-9">${this.escapeHtml(error.actual)}</div>
                </div>
            ` : ''}
            ${error.suggestion ? `
                <div class="row mt-3">
                    <div class="col-12">
                        <div class="alert alert-info">
                            <strong>修复建议:</strong><br>
                            ${this.escapeHtml(error.suggestion)}
                        </div>
                    </div>
                </div>
            ` : ''}
        `;

        modal.show();
    }

    /**
     * 下载报告
     */
    async downloadReport() {
        if (!this.sessionId) {
            this.showNotification('错误', '没有可用的校验结果', 'error');
            return;
        }

        try {
            this.updateStatus('生成报告中...');

            const reportResponse = await fetch(`/report/${this.sessionId}`);
            const reportResult = await reportResponse.json();

            if (!reportResult.success) {
                throw new Error(reportResult.error || '生成报告失败');
            }

            // 创建下载链接
            const blob = new Blob([reportResult.report_content], { type: 'text/plain; charset=utf-8' });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `校验报告_${new Date().getTime()}.txt`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);

            this.showNotification('成功', '报告下载完成', 'success');

        } catch (error) {
            console.error('Download report error:', error);
            this.showNotification('错误', `下载报告失败: ${error.message}`, 'error');
        } finally {
            this.updateStatus('校验完成');
        }
    }

    /**
     * 清除文档
     */
    async clearDocument() {
        if (this.sessionId) {
            try {
                await fetch(`/cleanup/${this.sessionId}`, { method: 'DELETE' });
            } catch (error) {
                console.error('Cleanup error:', error);
            }
        }

        // 重置UI
        this.sessionId = null;
        this.currentErrors = { global: [], local: [] };
        
        document.getElementById('document-content').style.display = 'none';
        document.getElementById('upload-area').style.display = 'flex';
        document.getElementById('error-stats').style.display = 'none';
        
        this.displayGlobalErrors([]);
        this.clearLocalErrors();
        
        // 重置文件输入
        document.getElementById('file-input').value = '';
        
        this.updateStatus('准备就绪');
        this.showNotification('成功', '文档已清除', 'success');
    }

    /**
     * 显示加载状态
     */
    showLoading(message = '正在处理...') {
        const loadingIndicator = document.getElementById('loading-indicator');
        const loadingMessage = document.getElementById('loading-message');
        
        loadingMessage.textContent = message;
        loadingIndicator.style.display = 'block';
    }

    /**
     * 隐藏加载状态
     */
    hideLoading() {
        document.getElementById('loading-indicator').style.display = 'none';
    }

    /**
     * 更新状态文本
     */
    updateStatus(status) {
        document.getElementById('status-text').textContent = status;
    }

    /**
     * 显示通知
     */
    showNotification(title, message, type = 'info') {
        const toast = document.getElementById('notification-toast');
        const toastHeader = toast.querySelector('.toast-header strong');
        const toastBody = document.getElementById('toast-message');
        const toastIcon = toast.querySelector('.toast-header i');

        // 设置图标和颜色
        const icons = {
            'success': 'fas fa-check-circle text-success',
            'error': 'fas fa-exclamation-circle text-danger',
            'warning': 'fas fa-exclamation-triangle text-warning',
            'info': 'fas fa-info-circle text-primary'
        };

        toastIcon.className = icons[type] || icons.info;
        toastHeader.textContent = title;
        toastBody.textContent = message;

        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();
    }

    /**
     * HTML转义
     */
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// 初始化应用
document.addEventListener('DOMContentLoaded', () => {
    new TurabianChecker();
});
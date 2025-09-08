// Turabian格式校验系统 - 简化版主JavaScript文件

let isProcessing = false;

document.addEventListener('DOMContentLoaded', function() {
    initializeUpload();
});

function initializeUpload() {
    const uploadZone = document.querySelector('.upload-zone');
    const fileInput = document.getElementById('file-input');
    const uploadButton = document.getElementById('upload-button');

    // 文件输入变化事件
    fileInput.addEventListener('change', function(e) {
        if (e.target.files.length > 0 && !isProcessing) {
            isProcessing = true;
            handleFileUpload(e.target.files[0]);
        }
    });

    // 拖拽上传功能
    uploadZone.addEventListener('dragover', function(e) {
        e.preventDefault();
        uploadZone.classList.add('dragover');
    });

    uploadZone.addEventListener('dragleave', function(e) {
        e.preventDefault();
        uploadZone.classList.remove('dragover');
    });

    uploadZone.addEventListener('drop', function(e) {
        e.preventDefault();
        uploadZone.classList.remove('dragover');
        
        if (e.dataTransfer.files.length > 0) {
            handleFileUpload(e.dataTransfer.files[0]);
        }
    });

    // 上传按钮点击 - 使用事件委托避免重复绑定
    if (uploadButton) {
        uploadButton.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            if (fileInput) {
                // 创建新的文件输入元素来触发文件选择
                const newFileInput = document.createElement('input');
                newFileInput.type = 'file';
                newFileInput.accept = '.docx,.doc';
                newFileInput.style.display = 'none';
                document.body.appendChild(newFileInput);
                
                newFileInput.click();
                
                // 监听新元素的变化事件
                newFileInput.addEventListener('change', function(e) {
                    if (e.target.files.length > 0) {
                        // 将文件传递给原始的文件输入元素
                        const dataTransfer = new DataTransfer();
                        dataTransfer.items.add(e.target.files[0]);
                        fileInput.files = dataTransfer.files;
                        
                        // 触发原始元素的change事件
                        const changeEvent = new Event('change', { bubbles: true });
                        fileInput.dispatchEvent(changeEvent);
                    }
                    
                    // 清理新元素
                    document.body.removeChild(newFileInput);
                });
            }
        });
    }

    // 上传区域点击（除了按钮）
    uploadZone.addEventListener('click', function(e) {
        // 如果点击的不是按钮，则触发文件选择
        if (e.target !== uploadButton && !uploadButton.contains(e.target)) {
            e.preventDefault();
            fileInput.click();
        }
    });
}

function handleFileUpload(file) {
    
    // 文件大小验证 (16MB = 16 * 1024 * 1024 bytes)
    const maxSize = 16 * 1024 * 1024;
    if (file.size > maxSize) {
        showError('文件大小超过16MB限制，请选择更小的文件。');
        return;
    }

    // 文件类型验证
    const allowedTypes = [
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document', // .docx
        'application/msword' // .doc
    ];
    
    const allowedExtensions = ['.doc', '.docx'];
    const fileExtension = '.' + file.name.split('.').pop().toLowerCase();
    
    if (!allowedTypes.includes(file.type) && !allowedExtensions.includes(fileExtension)) {
        showError('不支持的文件格式。请上传.doc或.docx格式的Word文档。');
        return;
    }

    // 显示加载状态
    showLoadingState();

    // 创建FormData对象
    const formData = new FormData();
    formData.append('file', file);

    // 发送文件到服务器
    fetch('/upload', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // 显示成功消息
            showSuccess('文件上传成功！正在跳转...');
            // 延迟跳转，让用户看到成功消息
            setTimeout(() => {
                window.location.href = `/document/${data.session_id}`;
            }, 1000);
        } else {
            showError(data.error || '上传失败，请重试。');
        }
    })
    .catch(error => {
        showError('网络错误，请检查连接后重试。');
    })
    .finally(() => {
        hideLoadingState();
        isProcessing = false;
    });
}

function showError(message) {
    // 创建错误提示
    const errorDiv = document.createElement('div');
    errorDiv.className = 'alert alert-danger alert-dismissible fade show position-fixed';
    errorDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    errorDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(errorDiv);
    
    // 3秒后自动关闭
    setTimeout(() => {
        if (errorDiv.parentNode) {
            errorDiv.remove();
        }
    }, 3000);
}

function showSuccess(message) {
    // 创建成功提示
    const successDiv = document.createElement('div');
    successDiv.className = 'alert alert-success alert-dismissible fade show position-fixed';
    successDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    successDiv.innerHTML = `
        <i class="fas fa-check-circle me-2"></i>${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(successDiv);
    
    // 3秒后自动关闭
    setTimeout(() => {
        if (successDiv.parentNode) {
            successDiv.remove();
        }
    }, 3000);
}

function showLoadingState() {
    const uploadButton = document.querySelector('.btn-upload');
    const uploadIcon = document.querySelector('.upload-icon-new');
    
    uploadButton.disabled = true;
    uploadButton.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Uploading...';
    
    if (uploadIcon) {
        uploadIcon.className = 'fas fa-spinner fa-spin upload-icon-new';
    }
}

function hideLoadingState() {
    const uploadButton = document.querySelector('.btn-upload');
    const uploadIcon = document.querySelector('.upload-icon-new');
    
    uploadButton.disabled = false;
    uploadButton.innerHTML = 'Upload from Device';
    
    if (uploadIcon) {
        uploadIcon.className = 'fas fa-cloud-upload-alt upload-icon-new';
    }
}
// 文档页面JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // 返回上传按钮事件
    document.getElementById('back-to-upload').addEventListener('click', function() {
        window.location.href = '/';
    });

    // 下载报告按钮事件（暂时禁用）
    document.getElementById('download-report').addEventListener('click', function() {
        // TODO: 实现下载报告功能
        alert('报告下载功能即将推出');
    });

    // 初始化页面
    initializeDocument();
});

function initializeDocument() {
    // 清理HTML属性文本显示
    cleanupAttributeText();
    
    // 自动执行文档校验
    performDocumentValidation();
    
    // 添加文档滚动监听
    const documentBody = document.getElementById('document-content');
    if (documentBody) {
        documentBody.addEventListener('scroll', function() {
            // TODO: 实现滚动时的错误高亮功能
        });
    }
    
    // 添加段落悬停监听
    setupParagraphHoverEvents();
}

function cleanupAttributeText() {
    // 查找所有包含属性文本的元素
    const documentContent = document.getElementById('document-content');
    if (!documentContent) return;
    
    // 使用更直接的方法：查找并删除包含属性文本的段落或文本节点
    const allElements = documentContent.querySelectorAll('*');
    
    allElements.forEach(element => {
        // 检查元素的文本内容
        if (element.textContent && element.textContent.includes('data-paragraph-index=')) {
            const lines = element.innerHTML.split('\n');
            const cleanLines = lines.filter(line => {
                const trimmed = line.trim();
                return !trimmed.startsWith('data-paragraph-index=') && 
                       !trimmed.match(/^data-paragraph-index="\d+"\s*id="paragraph-\d+"/) &&
                       !trimmed.match(/^data-paragraph-index="\d+"\s+id="paragraph-\d+"/);
            });
            
            if (cleanLines.length !== lines.length) {
                element.innerHTML = cleanLines.join('\n');
            }
        }
    });
    
    // 也清理直接的文本节点
    const walker = document.createTreeWalker(
        documentContent,
        NodeFilter.SHOW_TEXT,
        null,
        false
    );
    
    const textNodes = [];
    let node;
    while (node = walker.nextNode()) {
        textNodes.push(node);
    }
    
    textNodes.forEach(textNode => {
        if (textNode.nodeValue && textNode.nodeValue.includes('data-paragraph-index=')) {
            // 完全移除包含属性文本的节点
            const lines = textNode.nodeValue.split('\n');
            const cleanLines = lines.filter(line => {
                const trimmed = line.trim();
                return !trimmed.startsWith('data-paragraph-index=') && 
                       !trimmed.match(/^data-paragraph-index="\d+"\s*id="paragraph-\d+"/) &&
                       !trimmed.match(/^data-paragraph-index="\d+"\s+id="paragraph-\d+"/);
            });
            
            textNode.nodeValue = cleanLines.join('\n');
        }
    });
    
    // 确保段落标记样式正确应用
    ensureParagraphStyling();
}

function ensureParagraphStyling() {
    // 确保所有带有data-paragraph-index的元素都有正确的样式
    const elements = document.querySelectorAll('[data-paragraph-index]');
    elements.forEach(element => {
        // 确保CSS样式能正确应用
        element.style.position = 'relative';
    });
}


// 全局变量存储校验结果
let validationData = {
    all_issues: [],
    paragraph_issues: {} // 按段落索引分组的问题
};

function performDocumentValidation() {
    // 从URL获取session_id
    const pathParts = window.location.pathname.split('/');
    const sessionId = pathParts[pathParts.length - 1];
    
    if (!sessionId || sessionId === 'document') {
        console.error('无法获取session ID');
        return;
    }
    
    // 显示加载状态
    showValidationLoading();
    
    // 调用校验API
    fetch(`/validate/${sessionId}`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                console.log('校验成功:', data);
                processValidationResults(data);
            } else {
                console.error('校验失败:', data.error);
                showValidationError(data.error);
            }
        })
        .catch(error => {
            console.error('校验请求失败:', error);
            showValidationError('网络错误，校验失败');
        })
        .finally(() => {
            hideValidationLoading();
        });
}

function showValidationLoading() {
    // 显示加载中状态
    document.getElementById('all-error-list').innerHTML = `
        <div class="text-center text-muted py-4">
            <i class="fas fa-spinner fa-spin"></i>
            <div>正在校验文档...</div>
        </div>
    `;
}

function hideValidationLoading() {
    // 由processValidationResults处理内容更新
}

function showValidationError(message) {
    document.getElementById('all-error-list').innerHTML = `
        <div class="text-center text-danger py-4">
            <i class="fas fa-exclamation-circle"></i>
            <div>校验失败: ${message}</div>
        </div>
    `;
}

function processValidationResults(data) {
    // 合并所有问题并添加段落信息
    const allIssues = [...(data.global_issues || []), ...(data.local_issues || [])];
    
    // 为全局问题添加段落信息（如果它们没有的话）
    allIssues.forEach(issue => {
        // 确保每个问题都有段落号码显示
        if (!issue.paragraph_index && !issue.location) {
            issue.display_location = "全局问题";
        } else if (issue.paragraph_index) {
            issue.display_location = `段落 ${issue.paragraph_index}`;
            
            // 如果有具体文字位置，提取5个字符显示
            if (issue.actual && issue.actual.length > 0) {
                const textSnippet = issue.actual.substring(0, 5);
                issue.text_position = textSnippet + (issue.actual.length > 5 ? '...' : '');
            }
        } else if (issue.location) {
            issue.display_location = issue.location;
        }
    });
    
    // 存储校验数据
    validationData.all_issues = allIssues;
    validationData.paragraph_issues = {};
    
    // 按段落索引分组问题
    allIssues.forEach(issue => {
        const paragraphIndex = issue.paragraph_index;
        if (paragraphIndex) {
            if (!validationData.paragraph_issues[paragraphIndex]) {
                validationData.paragraph_issues[paragraphIndex] = [];
            }
            validationData.paragraph_issues[paragraphIndex].push(issue);
        }
    });
    
    // 统计信息已移除，不需要更新
    
    // 不显示所有问题，只显示提示信息
    displayEmptyState();
    
    // 更新计数显示
    updateErrorCountDisplay(allIssues.length);
    
    // 标记有问题的段落
    markProblematicParagraphs();
}

function displayAllIssues(issues, isSelected = false) {
    const container = document.getElementById('all-error-list');
    
    if (issues.length === 0) {
        container.innerHTML = `
            <div class="no-errors text-center text-muted py-4">
                <i class="fas fa-check-circle text-success"></i>
                <div>恭喜！没有发现问题</div>
            </div>
        `;
        return;
    }
    
    // 添加选中状态的标题
    const headerHtml = isSelected ? `
        <div class="selected-paragraph-header">
            <div class="d-flex justify-content-between align-items-center mb-2">
                <small class="text-primary">
                    <i class="fas fa-mouse-pointer me-1"></i>
                    已选中段落的问题
                </small>
                <button class="btn btn-sm btn-outline-secondary" onclick="clearSelection()">
                    <i class="fas fa-times"></i>
                </button>
            </div>
        </div>
    ` : '';
    
    const issuesHtml = issues.map(issue => `
        <div class="error-item" data-issue-id="${issue.id}" data-paragraph="${issue.paragraph_index || ''}">
            <div class="error-title ${getSeverityClass(issue.severity)}">
                <i class="fas ${getSeverityIcon(issue.severity)} me-1"></i>
                ${issue.title}
            </div>
            <div class="error-description">${issue.description}</div>
            <div class="error-location">
                <i class="fas fa-map-marker-alt me-1"></i>
                ${issue.display_location || issue.location || '位置未知'}
                ${issue.text_position ? `<br><small class="text-primary">文字位置: "${issue.text_position}"</small>` : ''}
            </div>
            ${issue.suggestion ? `<div class="error-suggestion text-info mt-1"><small><i class="fas fa-lightbulb me-1"></i>${issue.suggestion}</small></div>` : ''}
        </div>
    `).join('');
    
    container.innerHTML = headerHtml + issuesHtml;
}

function displayEmptyState() {
    const container = document.getElementById('all-error-list');
    
    container.innerHTML = `
        <div class="no-errors text-center text-muted py-4">
            <i class="fas fa-mouse-pointer"></i>
            <div>将鼠标悬停在文档段落上<br>查看相关问题</div>
        </div>
    `;
}


function updateErrorCountDisplay(count) {
    document.getElementById('error-count-display').textContent = `${count} 个问题`;
}

function getSeverityClass(severity) {
    switch (severity?.toLowerCase()) {
        case 'error': return 'text-danger';
        case 'warning': return 'text-warning';
        case 'info': return 'text-info';
        default: return 'text-secondary';
    }
}

function getSeverityIcon(severity) {
    switch (severity?.toLowerCase()) {
        case 'error': return 'fa-exclamation-circle';
        case 'warning': return 'fa-exclamation-triangle';
        case 'info': return 'fa-info-circle';
        default: return 'fa-question-circle';
    }
}

// 全局变量存储当前选中的段落
let currentSelectedParagraph = null;

function setupParagraphHoverEvents() {
    const documentContent = document.getElementById('document-content');
    if (!documentContent) return;
    
    // 为所有段落添加点击和悬停事件
    const paragraphs = documentContent.querySelectorAll('[data-paragraph-index]');
    
    paragraphs.forEach(paragraph => {
        // 点击事件 - 主要交互方式
        paragraph.addEventListener('click', function() {
            const paragraphIndex = this.getAttribute('data-paragraph-index');
            selectParagraph(this, paragraphIndex);
        });
        
        // 悬停事件 - 鼠标悬停时显示预览
        paragraph.addEventListener('mouseenter', function() {
            // 只有在没有选中段落时才响应悬停
            if (!currentSelectedParagraph) {
                const paragraphIndex = this.getAttribute('data-paragraph-index');
                this.classList.add('highlight-paragraph');
                showParagraphIssues(paragraphIndex, false); // false表示预览模式
            }
        });
        
        paragraph.addEventListener('mouseleave', function() {
            // 只有在没有选中段落时才移除悬停效果
            if (!currentSelectedParagraph) {
                this.classList.remove('highlight-paragraph');
                setTimeout(() => {
                    if (!currentSelectedParagraph && !document.querySelector('.highlight-paragraph')) {
                        displayEmptyState();
                    }
                }, 200);
            }
        });
    });
    
    // 为问题标志添加点击事件
    setupProblemIndicatorEvents();
}

function selectParagraph(paragraphElement, paragraphIndex) {
    // 移除之前选中段落的样式
    if (currentSelectedParagraph) {
        currentSelectedParagraph.classList.remove('selected-paragraph');
        currentSelectedParagraph.classList.remove('highlight-paragraph');
    }
    
    // 设置新的选中段落
    currentSelectedParagraph = paragraphElement;
    paragraphElement.classList.add('selected-paragraph');
    paragraphElement.classList.remove('highlight-paragraph'); // 移除悬停样式
    
    // 显示相关问题
    showParagraphIssues(paragraphIndex, true); // true表示选中模式
}

function showParagraphIssues(paragraphIndex, isSelected) {
    if (paragraphIndex && validationData.paragraph_issues[paragraphIndex]) {
        // 有问题，显示问题列表
        displayAllIssues(validationData.paragraph_issues[paragraphIndex], isSelected);
    } else {
        // 没有问题，显示相应提示
        displayNoIssuesForParagraph(paragraphIndex, isSelected);
    }
}

function setupProblemIndicatorEvents() {
    // 监听问题标志的点击事件（这些标志是通过CSS ::after伪元素创建的）
    document.addEventListener('click', function(event) {
        // 检查点击的是否在有问题标志的段落区域内
        const clickedElement = event.target;
        const paragraph = clickedElement.closest('[data-paragraph-index].has-issues');
        
        if (paragraph) {
            // 获取段落的位置信息
            const rect = paragraph.getBoundingClientRect();
            const clickX = event.clientX;
            const clickY = event.clientY;
            
            // 检查点击位置是否在问题标志区域内（段落右侧）
            const indicatorArea = {
                left: rect.right - 20,
                right: rect.right + 5,
                top: rect.top,
                bottom: rect.top + 20
            };
            
            if (clickX >= indicatorArea.left && clickX <= indicatorArea.right && 
                clickY >= indicatorArea.top && clickY <= indicatorArea.bottom) {
                
                event.stopPropagation(); // 阻止事件冒泡
                
                // 选中该段落并显示问题
                const paragraphIndex = paragraph.getAttribute('data-paragraph-index');
                selectParagraph(paragraph, paragraphIndex);
            }
        }
    });
}

function displayNoIssuesForParagraph(paragraphIndex, isSelected = false) {
    const container = document.getElementById('all-error-list');
    
    // 添加选中状态的标题
    const headerHtml = isSelected ? `
        <div class="selected-paragraph-header">
            <div class="d-flex justify-content-between align-items-center mb-2">
                <small class="text-primary">
                    <i class="fas fa-mouse-pointer me-1"></i>
                    已选中段落 ${paragraphIndex}
                </small>
                <button class="btn btn-sm btn-outline-secondary" onclick="clearSelection()">
                    <i class="fas fa-times"></i>
                </button>
            </div>
        </div>
    ` : '';
    
    const contentHtml = `
        <div class="no-errors text-center text-muted py-4">
            <i class="fas fa-check-circle text-success"></i>
            <div>段落 ${paragraphIndex}<br>没有发现问题</div>
        </div>
    `;
    
    container.innerHTML = headerHtml + contentHtml;
}

// 清除选中状态的函数
function clearSelection() {
    if (currentSelectedParagraph) {
        currentSelectedParagraph.classList.remove('selected-paragraph');
        currentSelectedParagraph.classList.remove('highlight-paragraph');
        currentSelectedParagraph = null;
    }
    
    // 恢复空状态显示
    displayEmptyState();
}


function markProblematicParagraphs() {
    // 先移除所有现有的问题标记
    const allParagraphs = document.querySelectorAll('[data-paragraph-index]');
    allParagraphs.forEach(p => p.classList.remove('has-issues'));
    
    // 为有问题的段落添加标记
    Object.keys(validationData.paragraph_issues).forEach(paragraphIndex => {
        const paragraph = document.querySelector(`[data-paragraph-index="${paragraphIndex}"]`);
        if (paragraph) {
            paragraph.classList.add('has-issues');
        }
    });
}
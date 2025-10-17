import streamlit as st
import streamlit.components.v1 as components
import os
import json
import re
from datetime import datetime
import streamlit as st
from data_source import DataSource, PaperData
from survey_generator import SurveyGenerator

# 移除了create_standalone_chart_html函数

def render_markdown_with_mermaid(text):
    """渲染包含 Mermaid 图表的 Markdown 文本"""
    # 查找 Mermaid 代码块
    mermaid_pattern = r'```mermaid\n([\s\S]*?)\n```'
    matches = list(re.finditer(mermaid_pattern, text))
    
    if not matches:
        # 如果没有找到 Mermaid 代码块，直接显示 markdown
        st.markdown(text)
        return
    
    # 分割文本
    current_pos = 0
    
    for i, match in enumerate(matches):
        # 显示 Mermaid 代码块之前的内容
        before = text[current_pos:match.start()]
        if before.strip():
            st.markdown(before)
        
        # 提取 Mermaid 代码
        mermaid_code = match.group(1).strip()
        
        # 直接显示图表，移除代码切换功能
        diagram_id = f"mermaid-diagram-{i}"
        
        # 转义Mermaid代码中的特殊字符
        escaped_mermaid_code = mermaid_code.replace('`', '\\`').replace('$', '\\$')
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <script src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>
            <style>
                body {{
                    margin: 0;
                    padding: 0;
                    width: 100vw;
                    overflow-x: auto;
                }}
                .mermaid-container {{
                    width: 100%;
                    min-width: 1200px;
                    height: 100%;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    min-height: 700px;
                    padding: 30px;
                    box-sizing: border-box;
                    overflow: auto;
                }}
                .mermaid-container svg {{
                    max-width: none !important;
                    width: auto !important;
                    height: auto !important;
                }}
                .error-message {{
                    color: red;
                    text-align: center;
                    padding: 20px;
                    font-family: Arial, sans-serif;
                }}
                .download-container {{
                    margin-top: 15px;
                    text-align: center;
                    padding: 10px;
                    background-color: #f8f9fa;
                    border-top: 1px solid #dee2e6;
                }}
            </style>
        </head>
        <body>
            <div id="{diagram_id}" class="mermaid-container"></div>
            <div class="download-container">
                <button onclick="downloadSVG()" style="padding: 10px 20px; background-color: #4CAF50; color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 16px; box-shadow: 0 2px 4px rgba(0,0,0,0.2);">📥 下载 SVG</button>
            </div>
            <script>
                mermaid.initialize({{
                    startOnLoad: false,
                    theme: 'default',
                    securityLevel: 'loose',
                    fontFamily: 'Arial, sans-serif'
                }});
                
                async function renderDiagram() {{
                    try {{
                        const diagramDefinition = `{escaped_mermaid_code}`;
                        console.log('渲染图表:', diagramDefinition);
                        
                        const {{ svg }} = await mermaid.render('{diagram_id}_svg', diagramDefinition);
                        document.getElementById('{diagram_id}').innerHTML = svg;
                        
                        console.log('图表渲染成功');
                    }} catch (error) {{
                        console.error('Mermaid 渲染错误:', error);
                        document.getElementById('{diagram_id}').innerHTML = 
                            '<div class="error-message">📊 图表渲染失败<br><small>' + error.message + '</small></div>';
                    }}
                }}
                
                // 等待页面加载完成后渲染
                if (document.readyState === 'loading') {{
                    document.addEventListener('DOMContentLoaded', renderDiagram);
                }} else {{
                    renderDiagram();
                }}
                
                function downloadSVG() {{
                    const svgElement = document.querySelector('#{diagram_id} svg');
                    if (!svgElement) {{
                        alert('❌ 没有找到 SVG 图表，请确保图表已正确渲染');
                        return;
                    }}
                    
                    try {{
                        const svgData = new XMLSerializer().serializeToString(svgElement);
                        const blob = new Blob([svgData], {{ type: 'image/svg+xml;charset=utf-8' }});
                        const url = URL.createObjectURL(blob);
                        
                        const a = document.createElement('a');
                        a.href = url;
                        a.download = 'mermaid-diagram-{i+1}.svg';
                        document.body.appendChild(a);
                        a.click();
                        document.body.removeChild(a);
                        URL.revokeObjectURL(url);
                        
                        console.log('SVG 下载成功');
                    }} catch (error) {{
                        console.error('下载失败:', error);
                        alert('❌ 下载失败: ' + error.message);
                    }}
                }}
            </script>
        </body>
        </html>
        """
        components.html(html, height=800, scrolling=True, width=None)
        
        current_pos = match.end()
    
    # 显示尾部 markdown
    tail = text[current_pos:]
    if tail.strip():
        st.markdown(tail)

# 页面配置
st.set_page_config(
    page_title="智能综述生成系统",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 标题
st.title("📚 智能论文综述生成系统")
st.markdown("基于 LangChain + DeepSeek 的智能论文检索和综述生成系统")

# 侧边栏配置
with st.sidebar:
    st.header("⚙️ 系统配置")
    
    # 数据源选择
    st.subheader("📊 数据源配置")
    data_source = st.selectbox(
        "选择数据源",
        ["ArXiv", "Papers with Code"],
        help="选择论文数据来源"
    )
    
    # API 配置
    st.subheader("🔑 DeepSeek API 配置")
    api_key = st.text_input(
        "API Key", 
        type="password", 
        value="sk-a89c7976401d431d9bc25a556c2fb812",
        help="请输入您的 DeepSeek API 密钥"
    )
    
    model_name = st.selectbox(
        "模型选择",
        ["deepseek-chat", "deepseek-coder"],
        help="选择要使用的 DeepSeek 模型"
    )

# 初始化会话状态
if 'papers' not in st.session_state:
    st.session_state.papers = []
if 'survey_generator' not in st.session_state:
    st.session_state.survey_generator = None
if 'api_configured' not in st.session_state:
    st.session_state.api_configured = False
if 'current_data_source' not in st.session_state:
    st.session_state.current_data_source = None

# 配置 API 和 SurveyGenerator 系统
def configure_survey_generator():
    if api_key:
        # 确定数据源
        selected_data_source = DataSource.ARXIV if data_source == "ArXiv" else DataSource.PWC
        
        # 检查是否需要重新创建SurveyGenerator系统
        if (st.session_state.survey_generator is None or 
            st.session_state.current_data_source != selected_data_source):
            
            # 创建新的SurveyGenerator系统
            st.session_state.survey_generator = SurveyGenerator(selected_data_source)
            st.session_state.current_data_source = selected_data_source
        
        # 设置LLM
        st.session_state.survey_generator.setup_llm(api_key, model_name)
        st.session_state.api_configured = True
        return True
    return False

# 主界面
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📖 论文搜索", "📝 综述生成", "📊 数据管理", "🎨 图表渲染", "🤖 智能问答"])

with tab1:
    st.header(f"📖 论文搜索 - {data_source}")
    
    # 添加加载已保存数据的选项
    st.subheader("📂 加载已保存的论文数据")
    
    col_load1, col_load2 = st.columns([3, 1])
    with col_load1:
        uploaded_file = st.file_uploader(
            "选择论文数据文件",
            type=['json'],
            help="上传之前保存的论文数据JSON文件"
        )
    
    with col_load2:
        if st.button("📥 加载数据", type="secondary"):
            if uploaded_file is not None:
                if not configure_survey_generator():
                    st.error("请先配置 DeepSeek API")
                else:
                    try:
                        # 保存上传的文件到临时位置
                        import tempfile
                        import os
                        
                        with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.json') as tmp_file:
                            tmp_file.write(uploaded_file.getvalue())
                            tmp_file_path = tmp_file.name
                        
                        # 使用SurveyGenerator加载数据
                        papers = st.session_state.survey_generator.load_papers(tmp_file_path)
                        st.session_state.papers = papers
                        
                        # 清理临时文件
                        os.unlink(tmp_file_path)
                        
                        st.success(f"✅ 成功加载 {len(papers)} 篇论文数据")
                        
                        # 显示统计信息（复用之前的代码）
                        github_count = sum(1 for p in papers if p.github_url)
                        
                        quality_scores = [p.paper_quality.get("综合评分", 0) for p in papers if p.paper_quality]
                        avg_score = sum(quality_scores) / len(quality_scores) if quality_scores else 0
                        high_quality_count = sum(1 for score in quality_scores if score >= 8)
                        col1, col2 = st.columns(2)
                        with col1:
                            st.metric("📄 论文总数", len(papers))
                            st.metric("💻 包含代码", github_count)

                        with col2:
                            st.metric("⭐ 平均评分", f"{avg_score:.1f}" if avg_score > 0 else "N/A")
                            st.metric("🏆 高质量论文", f"{high_quality_count}篇")
                            
                    except Exception as e:
                        st.error(f"加载论文数据失败: {str(e)}")
                        st.exception(e)
            else:
                st.warning("请先选择要加载的文件")
    
    st.divider()
    
    # 原有的搜索功能
    st.subheader("🔍 搜索新论文")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        search_keyword = st.text_input(
            "搜索关键词",
            placeholder="例如: semantic segmentation, transformer, computer vision",
            help="输入您想搜索的论文关键词"
        )
    
    with col2:
        max_results = st.number_input(
            "最大结果数",
            min_value=1,
            max_value=50,
            value=10,
            help="限制搜索结果数量"
        )
    
    # 显示数据源信息
    if data_source == "ArXiv":
        st.info("🔍 将从 ArXiv 搜索论文并自动提取 GitHub 代码仓库信息")
    else:
        st.info("🔍 将从 Papers with Code 搜索论文，包含代码实现、数据集和性能指标")
    
    if st.button("🔍 开始搜索", type="primary"):
        if not search_keyword:
            st.error("请输入搜索关键词")
        elif not configure_survey_generator():
            st.error("请先配置 DeepSeek API")
        else:
            with st.spinner(f"正在使用 {data_source} 搜索论文..."):
                try:
                    # 使用SurveyGenerator搜索和预处理
                    papers = st.session_state.survey_generator.search_and_preprocess(search_keyword, max_results)
                    st.session_state.papers = papers
                    
                    # 保存数据
                    filename = f"papers_{data_source.lower().replace(' ', '_')}.json"
                    st.session_state.survey_generator.save_papers(search_keyword, papers, filename)
                    
                    st.success(f"✅ 成功处理 {len(papers)} 篇论文并构建索引")
                    
                    # 显示统计信息
                    github_count = sum(1 for p in papers if p.github_url)
                    
                    # 计算质量评分统计
                    quality_scores = [p.paper_quality.get("综合评分", 0) for p in papers if p.paper_quality]
                    avg_score = sum(quality_scores) / len(quality_scores) if quality_scores else 0
                    high_quality_count = sum(1 for score in quality_scores if score >= 8)
                    
                    # 计算内容提取统计
                    method_extracted = sum(1 for p in papers if p.paper_content and p.paper_content.get("方法名称") != "解析失败")
                    innovation_extracted = sum(1 for p in papers if p.paper_content and p.paper_content.get("创新点") != "解析失败")
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("📄 论文总数", len(papers))
                        st.metric("💻 包含代码", github_count)
                    with col2:
                        st.metric("⭐ 平均评分", f"{avg_score:.1f}" if avg_score > 0 else "N/A")
                        st.metric("🏆 高质量论文", f"{high_quality_count}篇")
                    
                    # 显示详细处理信息
                    st.subheader("🔍 处理详情")
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.info(f"✅ 成功提取方法名称: {method_extracted}/{len(papers)} 篇")
                    with col2:
                        st.info(f"✅ 成功提取创新点: {innovation_extracted}/{len(papers)} 篇")
                    with col3:
                        if quality_scores:
                            st.info(f"✅ 质量评估完成: {len(quality_scores)}/{len(papers)} 篇")
                        else:
                            st.warning("⚠️ 质量评估未完成")
                    
                    # 显示质量分布
                    if quality_scores:
                        st.subheader("📊 质量评分分布")
                        score_ranges = {
                            "9-10分 (优秀)": sum(1 for s in quality_scores if s >= 9),
                            "8-8.9分 (良好)": sum(1 for s in quality_scores if 8 <= s < 9),
                            "7-7.9分 (合格)": sum(1 for s in quality_scores if 7 <= s < 8),
                            "7分以下 (待改进)": sum(1 for s in quality_scores if s < 7)
                        }
                        
                        cols = st.columns(4)
                        for i, (range_name, count) in enumerate(score_ranges.items()):
                            with cols[i]:
                                st.metric(range_name, f"{count}篇")
                        
                except Exception as e:
                    st.error(f"搜索过程中出现错误: {str(e)}")
                    st.exception(e)
    
    # 显示搜索结果
    if st.session_state.papers:
        st.subheader("📋 搜索结果")
        
        for i, paper in enumerate(st.session_state.papers):
            with st.expander(f"📄 {paper.title[:100]}..."):
                st.write(f"**作者:** {', '.join(paper.authors)}")
                st.write(f"**发布时间:** {paper.published or '未知'}")
                st.write(f"**摘要:** {paper.summary[:500]}...")
                if paper.pdf_url:
                    st.write(f"**PDF链接:** [下载PDF]({paper.pdf_url})")
                
                # 显示 GitHub 信息
                if paper.github_info:
                    github_info = paper.github_info
                    st.write(f"**🔗 GitHub仓库:** [查看代码]({github_info.get('url', '')})")
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("⭐ Stars", github_info.get('stars', 0))
                    with col2:
                        st.metric("🍴 Forks", github_info.get('forks', 0))
                    with col3:
                        st.write(f"**语言:** {github_info.get('language', '未知')}")
                
                # 显示 Papers with Code 信息
                if paper.code_info:
                    st.write("**💻 代码实现:**")
                    if isinstance(paper.code_info, dict) and paper.code_info.get('results'):
                        for repo in paper.code_info['results'][:3]:  # 显示前3个代码仓库
                            st.write(f"- [{repo.get('name', '未知')}]({repo.get('url', '#')})")
                
                if paper.dataset_info:
                    st.write("**📊 相关数据集:**")
                    if isinstance(paper.dataset_info, dict) and paper.dataset_info.get('results'):
                        for dataset in paper.dataset_info['results'][:3]:  # 显示前3个数据集
                            st.write(f"- {dataset.get('name', '未知')}")
                
                if paper.metrics:
                    st.write("**📈 性能指标:**")
                    if isinstance(paper.metrics, dict) and paper.metrics.get('results'):
                        for metric in paper.metrics['results'][:3]:  # 显示前3个指标
                            task = metric.get('task', {}).get('name', '未知任务')
                            dataset = metric.get('dataset', {}).get('name', '未知数据集')
                            st.write(f"- {task} on {dataset}")
                            if metric.get('metrics'):
                                for m in metric['metrics'][:2]:  # 显示前2个指标值
                                    st.write(f"  - {m.get('name', '未知指标')}: {m.get('value', 'N/A')}")
                
                # 显示AI提取的论文内容
                if paper.paper_content:
                    st.write("**🤖 AI内容提取:**")
                    content = paper.paper_content
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        if content.get("方法名称") and content.get("方法名称") != "解析失败":
                            st.write(f"**方法名称:** {content['方法名称']}")
                        if content.get("数据集") and content.get("数据集") != "解析失败":
                            st.write(f"**使用数据集:** {content['数据集']}")
                    
                    with col2:
                        if content.get("创新点") and content.get("创新点") != "解析失败":
                            st.write(f"**主要创新点:** {content['创新点'][:200]}..." if len(content['创新点']) > 200 else f"**主要创新点:** {content['创新点']}")
                    
                    if content.get("实验结果") and content.get("实验结果") != "解析失败":
                        st.write(f"**实验结果:** {content['实验结果'][:300]}..." if len(content['实验结果']) > 300 else f"**实验结果:** {content['实验结果']}")
                
                # 显示AI质量评估
                if paper.paper_quality:
                    st.write("**⭐ AI质量评估:**")
                    quality = paper.paper_quality
                    
                    # 显示综合评分
                    score = quality.get("综合评分", 0)
                    if score >= 9:
                        score_color = "🟢"
                    elif score >= 8:
                        score_color = "🟡"
                    elif score >= 7:
                        score_color = "🟠"
                    else:
                        score_color = "🔴"
                    
                    st.write(f"**综合评分:** {score_color} {score}/10")
                    
                    # 显示各项评分
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        if quality.get("创新性"):
                            st.write(f"创新性: {quality['创新性']}/10")
                        if quality.get("技术深度"):
                            st.write(f"技术深度: {quality['技术深度']}/10")
                    with col2:
                        if quality.get("实验严谨性"):
                            st.write(f"实验严谨性: {quality['实验严谨性']}/10")
                        if quality.get("影响力"):
                            st.write(f"影响力: {quality['影响力']}/10")
                    with col3:
                        if quality.get("代码质量"):
                            st.write(f"代码质量: {quality['代码质量']}/10")
                        if quality.get("写作质量"):
                            st.write(f"写作质量: {quality['写作质量']}/10")
                    
                    # 显示评估理由
                    if quality.get("评估理由"):
                        if st.button(f"查看详细评估理由 #{i+1}", key=f"reason_{i}"):
                            st.text_area("评估理由", quality["评估理由"], height=150, disabled=True, key=f"reason_text_{i}")

with tab2:
    st.header("📝 综述生成")
    
    if not st.session_state.survey_generator:
        st.warning("⚠️ 请先配置API并搜索论文以构建知识库")
    else:
        st.subheader("📝 综述生成配置")
        
        # 综述主题输入
        survey_topic = st.text_input(
            "综述主题",
            value="研究主题",
            help="请输入要生成综述的主题"
        )
        
        # 显示当前论文状态
        if st.session_state.papers:
            st.info(f"📄 当前已加载 {len(st.session_state.papers)} 篇论文，可以开始生成综述")
            
            # 生成综述按钮  
            if st.button("📝 生成综述", type="primary"):
                with st.spinner("正在生成综述，这可能需要几分钟时间..."):
                    try:
                        papers_references, papers_evolution, papers_survey = st.session_state.survey_generator.generate_survey(survey_topic, st.session_state.papers)
                        
                        # 拼接完整的综述结果
                        complete_survey = papers_survey + "\n\n" + papers_references
                        
                        st.success("✅ 综述生成完成")
                        
                        # 显示生成的综述
                        st.subheader("📖 生成的综述")
                        st.markdown(complete_survey)
                        
                        # 提供下载选项
                        st.download_button(
                            label="📥 下载综述 (Markdown)",
                            data=complete_survey,
                            file_name=f"survey_{survey_topic.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                            mime="text/markdown"
                        )
                        
                        # 保存到文件
                        filename = f"survey_{survey_topic.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
                        from survey_generator import save_survey
                        save_survey(papers_references, papers_evolution, papers_survey, filename)
                        st.info(f"综述已保存到文件: {filename}")
                        
                    except Exception as e:
                        st.error(f"综述生成失败: {str(e)}")
                        st.exception(e)
                with st.spinner("正在生成海报，这可能需要几分钟时间..."):
                    try:
                        poster_html = st.session_state.survey_generator.generate_poster(complete_survey)
                        st.success("✅ 海报生成完成")
                        
                        # 显示生成的海报
                        st.subheader("📖 生成的海报")
                        html_pattern = r'```html\n([\s\S]*?)\n```'
                        matches = list(re.finditer(html_pattern, poster_html))

                        if not matches:
                            # 如果没有找到 Mermaid 代码块，直接显示 markdown
                            st.warning("海报生成出错")
                        else:
                            for match in matches:
                                poster_html=match.group(1).strip()
                                components.html(poster_html, height=800)
                        with open("poster.html", 'w', encoding='utf-8') as f:
                            f.write(poster_html)
                        # 提供下载选项
                        st.download_button(
                            label="📥 下载海报 (HTML)",
                            data=poster_html,
                            file_name=f"poster_{survey_topic.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html",
                            mime="text/html"
                        )
                        
                        st.info("💡 此文件包含完整的海报信息")
                        
                    except Exception as e:
                        st.error(f"海报生成失败: {str(e)}")
                        st.exception(e)

        else:
            st.warning("⚠️ 请先在'论文搜索'标签页中搜索并加载论文数据")
        
        # 显示系统状态
        if st.session_state.survey_generator:
            st.subheader("📊 系统状态")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("📄 论文数量", len(st.session_state.papers) if st.session_state.papers else 0)
            with col2:
                st.metric("🔍 数据源", str(st.session_state.current_data_source.value) if st.session_state.current_data_source else "未选择")
            with col3:
                generator_status = "✅ 已配置" if st.session_state.survey_generator else "❌ 未配置"
                st.metric("🤖 生成器状态", generator_status)

with tab3:
    st.header("📊 数据管理")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("💾 数据保存")
        if st.session_state.papers:
            st.success(f"当前已加载 {len(st.session_state.papers)} 篇论文")
            
            # 输入保存主题
            save_topic = st.text_input(
                "数据主题",
                value="研究主题",
                help="为保存的数据指定一个主题名称"
            )
            
            if st.button("📥 导出数据"):
                if st.session_state.survey_generator:
                    try:
                        # 使用SurveyGenerator的save_papers方法
                        filename = f"papers_{save_topic.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                        st.session_state.survey_generator.save_papers(save_topic, st.session_state.papers, filename)
                        
                        # 读取保存的文件内容用于下载
                        with open(filename, 'r', encoding='utf-8') as f:
                            json_content = f.read()
                        
                        st.download_button(
                            label="📥 下载完整数据文件",
                            data=json_content,
                            file_name=filename,
                            mime="application/json",
                            help="包含AI提取内容和质量评估的完整数据"
                        )
                        
                        st.success(f"✅ 数据已保存到: {filename}")
                        st.info("💡 此文件包含完整的论文信息、AI提取的内容和质量评估数据")
                        
                    except Exception as e:
                        st.error(f"保存数据失败: {str(e)}")
                        st.exception(e)
                else:
                    st.error("请先配置 SurveyGenerator")
        else:
            st.info("暂无数据")
    
    with col2:
        st.subheader("📂 数据加载")
        uploaded_file = st.file_uploader(
            "上传论文数据文件",
            type=['json'],
            help="上传之前保存的论文数据JSON文件（支持完整格式和简化格式）"
        )
        
        if uploaded_file is not None:
            if not configure_survey_generator():
                st.error("请先配置 DeepSeek API")
            else:
                try:
                    # 保存上传的文件到临时位置
                    import tempfile
                    import os
                    
                    with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.json') as tmp_file:
                        tmp_file.write(uploaded_file.getvalue())
                        tmp_file_path = tmp_file.name
                    
                    try:
                        # 首先尝试使用SurveyGenerator的load_papers方法（支持完整格式）
                        papers = st.session_state.survey_generator.load_papers(tmp_file_path)
                        st.session_state.papers = papers
                        st.success(f"✅ 成功加载 {len(papers)} 篇论文（完整格式）")
                        
                        # 显示加载的数据统计
                        github_count = sum(1 for p in papers if p.github_info or p.code_info)
                        dataset_count = sum(1 for p in papers if p.dataset_info)
                        metrics_count = sum(1 for p in papers if p.metrics)
                        
                        # 检查是否包含AI处理结果
                        content_count = sum(1 for p in papers if p.paper_content)
                        quality_count = sum(1 for p in papers if p.paper_quality)
                        
                        col_stat1, col_stat2, col_stat3 = st.columns(3)
                        with col_stat1:
                            st.metric("📄 论文总数", len(papers))
                            st.metric("💻 包含代码", github_count)
                        with col_stat2:
                            st.metric("📊 包含数据集", dataset_count)
                            st.metric("📈 包含指标", metrics_count)
                        with col_stat3:
                            st.metric("🤖 AI内容提取", content_count)
                            st.metric("⭐ AI质量评估", quality_count)
                        
                        if content_count > 0 or quality_count > 0:
                            st.info("💡 检测到AI处理结果，可直接用于综述生成")
                        else:
                            st.warning("⚠️ 未检测到AI处理结果，可能需要重新处理")
                            
                    except Exception as load_error:
                        # 如果加载失败，尝试兼容旧格式
                        st.warning("尝试使用兼容模式加载...")
                        
                        with open(tmp_file_path, 'r', encoding='utf-8') as f:
                            papers_data = json.load(f)
                        
                        # 兼容旧格式
                        if isinstance(papers_data, list):
                            papers_list = papers_data
                        else:
                            papers_list = papers_data.get('papers', papers_data)
                        
                        papers_objects = []
                        for paper_dict in papers_list:
                            paper = PaperData(
                                title=paper_dict.get('title', ''),
                                authors=paper_dict.get('authors', []),
                                summary=paper_dict.get('summary', ''),
                                arxiv_id=paper_dict.get('arxiv_id', ''),
                                published=paper_dict.get('published'),
                                pdf_url=paper_dict.get('pdf_url'),
                                github_url=paper_dict.get('github_url'),
                                github_info=paper_dict.get('github_info'),
                                code_info=paper_dict.get('code_info'),
                                dataset_info=paper_dict.get('dataset_info'),
                                metrics=paper_dict.get('metrics')
                            )
                            papers_objects.append(paper)
                        
                        st.session_state.papers = papers_objects
                        st.success(f"✅ 成功加载 {len(papers_objects)} 篇论文（兼容格式）")
                        st.info("💡 建议重新保存为完整格式以获得更好的功能支持")
                    
                    # 清理临时文件
                    os.unlink(tmp_file_path)
                    
                except Exception as e:
                    st.error(f"加载论文数据失败: {str(e)}")
                    st.exception(e)

    
    # 系统状态
    st.subheader("🔧 系统状态")
    status_col1, status_col2, status_col3, status_col4 = st.columns(4)
    
    with status_col1:
        api_status = "✅ 已配置" if st.session_state.api_configured else "❌ 未配置"
        st.metric("API 状态", api_status)
    
    with status_col2:
        papers_count = len(st.session_state.papers) if st.session_state.papers else 0
        st.metric("论文数量", papers_count)
    
    with status_col3:
        github_count = sum(1 for paper in st.session_state.papers if paper.github_info) if st.session_state.papers else 0
        st.metric("GitHub链接", github_count)
    
    with status_col4:
        generator_status = "✅ 已构建" if st.session_state.survey_generator else "❌ 未构建"
        st.metric("综述生成器", generator_status)
    
    # 显示论文列表
    if st.session_state.papers:
        with st.expander("📋 论文列表"):
            for i, paper in enumerate(st.session_state.papers):
                authors_str = ', '.join(paper.authors[:3])
                if len(paper.authors) > 3:
                    authors_str += f" 等{len(paper.authors)}人"
                st.write(f"{i+1}. **{paper.title}** - {authors_str}")
                if paper.github_info:
                    st.write(f"   🔗 GitHub: {paper.github_info.get('url', 'N/A')}")
                if paper.code_info:
                    st.write(f"   💻 代码实现: 可用")

with tab4:
    if not st.session_state.survey_generator:
        st.warning("⚠️ 请先配置API并搜索论文以构建知识库")
    else:
        st.header("🎨 图表渲染")

        # 全局引入 Mermaid.js 并初始化
        st.markdown("""
        <script>
            if (!window.mermaidLoaded) {
                window.mermaidLoaded = true;
                var script = document.createElement('script');
                script.src = "https://cdn.jsdelivr.net/npm/mermaid@10.6.1/dist/mermaid.min.js";
                script.onload = function () {
                    mermaid.initialize({
                        startOnLoad: false,
                        theme: 'base',
                        securityLevel: 'loose'
                    });
                    console.log("Mermaid 已加载并初始化");
                };
                document.head.appendChild(script);
            }
        </script>
        """, unsafe_allow_html=True)
        
        # 检查是否有已加载的论文
        if not st.session_state.papers:
            st.warning("⚠️ 请先搜索并加载论文数据")
        else:
            # 检查是否有现成的综述（包括session中的和文件中的）
            import os
            import glob
            
            # 检查session中是否有刚生成的综述
            has_session_survey = False
            session_survey_content = ""
            
            # 查找最近生成的综述文件
            survey_files = glob.glob("*.md") + glob.glob("*survey*.md") + glob.glob("*Survey*.md")
            survey_files = [f for f in survey_files if os.path.isfile(f)]
            
            # 检查是否有最近生成的综述文件（通过文件修改时间判断）
            recent_survey_files = []
            if survey_files:
                import time
                current_time = time.time()
                for file in survey_files:
                    file_time = os.path.getmtime(file)
                    # 如果文件是在最近10分钟内修改的，认为是最近生成的
                    if current_time - file_time < 600:  # 10分钟 = 600秒
                        recent_survey_files.append(file)
            
            if recent_survey_files or survey_files or True:
                st.subheader("📄 检测到现成综述")
                
                # 构建选项列表
                options = ["重新生成"]
                
                # 添加最近生成的文件（标记为推荐）
                if recent_survey_files:
                    for file in recent_survey_files:
                        options.append(f"🔥 {file} (最近生成)")
                
                # 添加其他文件
                for file in survey_files:
                    if file not in recent_survey_files:
                        options.append(file)
                
                # 显示找到的综述文件
                selected_survey = st.selectbox(
                    "选择要使用的综述文件:",
                    options=options,
                    help="选择现有综述文件或重新生成。🔥标记的是最近10分钟内生成的文件"
                )
                
                if selected_survey != "重新生成":
                    # 处理文件名（去除🔥标记和说明）
                    actual_filename = selected_survey
                    if selected_survey.startswith("🔥 "):
                        actual_filename = selected_survey.replace("🔥 ", "").replace(" (最近生成)", "")
                    
                    if st.button("📖 使用现成综述生成图表", type="primary"):
                        try:
                            with open(actual_filename, 'r', encoding='utf-8') as f:
                                existing_survey = f.read()
                            
                            # 显示使用的文件信息
                            if selected_survey.startswith("🔥 "):
                                st.info(f"🔥 正在使用最近生成的综述: {actual_filename}")
                            else:
                                st.info(f"📄 正在使用综述文件: {actual_filename}")
                            
                            
                            with st.spinner("正在基于现成综述生成算法演进图..."):
                                # 使用现成综述内容生成图表
                                survey_topic = st.text_input("请输入综述标题", value="基于已有综述的算法演进图")
                                papers_graph = st.session_state.survey_generator.generate_graph(topic=survey_topic, papers=st.session_state.papers, survey=existing_survey)
                            
                                st.success("✅ 基于现成综述生成完成")
                                st.write("**算法演进图:**")
                                
                                # 移除了新窗口打开功能
                                
                                with st.spinner("正在渲染 Mermaid 图表..."):
                                    render_markdown_with_mermaid(papers_graph)
                                
                                # 保存原始输出
                                st.session_state.chart_output = papers_graph
                                st.success("✅ 内容渲染完成！")
                                
                        except Exception as e:
                            st.error(f"使用现成综述生成失败: {str(e)}")
                    
                    # 移除了预览选中的综述功能
                
                st.divider()
            
            # 重新生成选项
            st.subheader("🔄 重新生成算法演进图")
            
            # 生成算法演进图的提示词

            if st.button("🎯 重新生成算法演进图", type="secondary"):
                with st.spinner("正在重新生成算法演进图..."):
                    try:
                        # 使用survey_generator生成内容

                        
                        survey_topic = st.text_input("请输入综述标题", value="基于已有综述的算法演进图")
                        papers_graph = st.session_state.survey_generator.generate_graph(topic=survey_topic, papers=st.session_state.papers, survey=existing_survey)
                    
                        st.success("✅ 基于现成综述生成完成")
                        st.write("**算法演进图:**")
                        
                        # 移除了新窗口打开功能
                        
                        with st.spinner("正在渲染 Mermaid 图表..."):
                            render_markdown_with_mermaid(papers_graph)
                        
                        # 保存原始输出
                        st.session_state.chart_output = papers_graph
                        st.success("✅ 内容渲染完成！")
                        
                    except Exception as e:
                        st.error(f"重新生成失败: {str(e)}")
            
            # 下载功能
            if hasattr(st.session_state, 'chart_output'):
                st.download_button(
                    label="📥 下载原始内容",
                    data=st.session_state.chart_output,
                    file_name="algorithm_evolution_chart.txt",
                    mime="text/plain"
                )
with tab5:
    st.header("🤖 智能问答")
    
    # 检查系统是否已配置
    if not st.session_state.survey_generator or not st.session_state.api_configured:
        st.warning("⚠️ 请先在侧边栏配置 DeepSeek API")
        st.stop()
    
    # 检查是否有论文数据
    if not st.session_state.papers:
        st.warning("⚠️ 请先搜索或加载论文数据")
        st.stop()
    else:
        # 查询类型选择
        st.subheader("🔍 查询类型")
        query_type = st.selectbox(
            "选择查询类型",
            ["comprehensive", "paper_analysis"],
            help="选择不同的查询模式"
        )
        # 添加选择特定文章或代码的功能
        selected_papers = None
        selected = []
        if query_type =="comprehensive":
            selected = st.session_state.papers

        elif query_type == "paper_analysis":
            # 如果选择了论文分析模式，显示论文选择框
            if st.session_state.papers:
                paper_titles = [paper.title for paper in st.session_state.papers]
                selected_papers = st.multiselect(
                    "选择要分析的论文",
                    paper_titles,
                    help="选择特定的论文进行分析，不选择则分析所有相关论文"
                )
                for paper in st.session_state.papers:
                    if paper.title in selected_papers:
                        selected.append(paper)

        if selected is None:
            st.warning("⚠️ 没有选择数据")
            st.stop()
        else:
            # 创建rag
            # 添加手动创建RAG按钮
            if st.button("🔧 手动创建RAG索引"):
                # 检查是否需要重新创建RAG
                need_rebuild = True
                if hasattr(st.session_state, 'last_selected') and hasattr(st.session_state, 'survey_generator'):
                    if st.session_state.last_selected == selected and hasattr(st.session_state.survey_generator.rag, 'index') and st.session_state.survey_generator.rag.index is not None:
                        need_rebuild = False

                if need_rebuild:
                    # 创建rag
                    st.info("📚 正在构建RAG索引...")
                    try:
                        st.session_state.survey_generator.setup_rag(selected)
                        st.session_state.last_selected = selected
                        st.success("✅ RAG索引构建完成")
                    except Exception as e:
                        st.error(f"❌ RAG索引构建失败: {str(e)}")
                        st.stop()
        
            # 检查RAG是否已创建
            if hasattr(st.session_state.survey_generator.rag, 'index') and st.session_state.survey_generator.rag.index is not None:
                st.info("ℹ️ RAG索引已构建")
            else:
                st.warning("⚠️ 请先点击按钮创建RAG索引")
                st.stop()
        # 预设问题
        st.subheader("💡 预设问题")
        preset_questions = []
        if query_type == "comprehensive":
            preset_questions = [
                "这些论文中有哪些主要的算法创新？",
                "请总结这些研究的核心贡献",
                "有哪些代码实现可以参考？",
                "这些方法的性能如何？"
            ]
        elif query_type == "paper_analysis":
            preset_questions = [
                "请总结论文的创新点？",
                "请总结论文的核心贡献",
            ]


        for question in preset_questions:
            if st.button(question, key=f"preset_{question}"):
                with st.spinner("🔍 正在分析..."):
                    try:
                        response_text = st.session_state.survey_generator.generate_QA(question)
                        st.success("✅ 分析完成")
                        st.write("**回答:**")
                        render_markdown_with_mermaid(response_text)


                        # 显示来源
                        with st.expander("📚 参考来源"):
                            shown_titles = set()
                            for i, title in enumerate(selected_papers):
                                st.write(f"**来源 {i + 1}:**")
                                # st.write(source['text'])
                                # st.write(f"**元数据:** {source['metadata']}")
                                st.write(title)

                    except Exception as e:
                        st.error(f"❌ 查询失败: {str(e)}")

        # 自定义问题
        st.subheader("❓ 自定义问题")
        user_question = st.text_input("请输入您的问题:")

        col1, col2 = st.columns([3, 1])
        with col1:
            if st.button("🔍 提问") and user_question:
                with st.spinner("🔍 正在分析..."):
                    try:
                        response_text = st.session_state.survey_generator.generate_QA(question)
                        st.success("✅ 分析完成")
                        st.write("**回答:**")
                        render_markdown_with_mermaid(response_text)

                        # 显示来源
                        with st.expander("📚 参考来源"):
                            shown_titles = set()
                            for i, title in enumerate(selected_papers):
                                st.write(f"**来源 {i + 1}:**")
                                # st.write(source['text'])
                                # st.write(f"**元数据:** {source['metadata']}")
                                st.write(title)

                    except Exception as e:
                        st.error(f"❌ 查询失败: {str(e)}")


        # 显示系统状态
    if st.session_state.survey_generator:
        st.subheader("📊 系统状态")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("📄 论文数量", len(st.session_state.papers) if st.session_state.papers else 0)
        with col2:
            st.metric("🔍 数据源", str(st.session_state.current_data_source.value) if st.session_state.current_data_source else "未选择")
        with col3:
            index_status = "✅ 已构建" if (hasattr(st.session_state.survey_generator.rag, 'index') and st.session_state.survey_generator.rag.index is not None) else "❌ 未构建"
            st.metric("📚 索引状态", index_status)

# 页脚
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center'>
        <p>🚀 基于 LangChain + DeepSeek 和 Streamlit 构建的智能综述生成系统</p>
        <p>支持 ArXiv/Papers with Code 论文搜索、质量评估和自动综述生成</p>
    </div>
    """,
    unsafe_allow_html=True
)

if __name__ == "__main__":
    # 使用 Streamlit 内部 API 启动
    try:
        import streamlit.web.cli as stcli
        import sys

        # 设置命令行参数
        sys.argv = ["streamlit", "run", __file__]
        stcli.main()
    except Exception as e:
        print(f"启动失败：{e}")
        print("请手动运行：streamlit run app.py")
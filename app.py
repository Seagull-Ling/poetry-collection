import streamlit as st
import matplotlib.pyplot as plt
from data_manager import poetry_manager


plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'KaiTi', 'FangSong']
plt.rcParams['axes.unicode_minus'] = False


def init_session():
    if 'search_results' not in st.session_state:
        st.session_state.search_results = []
    if 'selected_uuid' not in st.session_state:
        st.session_state.selected_uuid = None
    if 'show_detail' not in st.session_state:
        st.session_state.show_detail = False
    if 'search_keyword' not in st.session_state:
        st.session_state.search_keyword = ""
    if 'search_author' not in st.session_state:
        st.session_state.search_author = ""
    if 'search_dynasty' not in st.session_state:
        st.session_state.search_dynasty = ""
    if 'search_collection' not in st.session_state:
        st.session_state.search_collection = ""
    if 'game_input' not in st.session_state:
        st.session_state.game_input = ""


def go_to_detail(uuid):
    st.session_state.selected_uuid = uuid
    st.session_state.show_detail = True


def go_to_search():
    st.session_state.selected_uuid = None
    st.session_state.show_detail = False


def show_search_page():
    st.header("诗词搜索")
    
    col1, col2 = st.columns(2)
    
    with col1:
        keyword = st.text_input("关键词（搜索标题或内容）", value=st.session_state.search_keyword)
        author = st.text_input("作者", value=st.session_state.search_author)
    
    with col2:
        dynasties = [''] + poetry_manager.get_all_dynasties()
        dynasty_index = 0
        if st.session_state.search_dynasty in dynasties:
            dynasty_index = dynasties.index(st.session_state.search_dynasty)
        dynasty = st.selectbox("朝代", dynasties, index=dynasty_index)
        
        collections = [''] + poetry_manager.get_all_collections()
        collection_index = 0
        if st.session_state.search_collection in collections:
            collection_index = collections.index(st.session_state.search_collection)
        collection = st.selectbox("出处", collections, index=collection_index)
    
    search_button = st.button("搜索")
    
    if search_button:
        st.session_state.search_keyword = keyword
        st.session_state.search_author = author
        st.session_state.search_dynasty = dynasty
        st.session_state.search_collection = collection
        
        results = poetry_manager.search_poems(
            keyword=keyword,
            author=author,
            dynasty=dynasty,
            collection=collection,
            limit=100
        )
        st.session_state.search_results = results
    
    if st.session_state.search_results:
        results = st.session_state.search_results
        st.success("找到 " + str(len(results)) + " 首诗词")
        
        for poem in results:
            title = poem.get('title', '无题')
            author_name = poem.get('author', '未知')
            dynasty_name = poem.get('dynasty', '未知')
            uuid = poem.get('uuid', '')
            expander_title = title + " - " + author_name + " (" + dynasty_name + ")"
            
            with st.expander(expander_title):
                col_a, col_b, col_c = st.columns([1, 1, 2])
                with col_a:
                    st.markdown("**作者:** " + author_name)
                with col_b:
                    st.markdown("**朝代:** " + dynasty_name)
                with col_c:
                    collection_info = poem.get('collection_info', {})
                    if isinstance(collection_info, dict):
                        st.markdown("**出处:** " + collection_info.get('collection', '未知'))
                
                content = poem.get('content', '')
                lines = content.split('\n')[:5]
                preview = '\n'.join(lines)
                if len(content) > len(preview):
                    preview += '\n...'
                
                st.markdown("**正文片段:**")
                st.code(preview)
                
                detail_key = "detail_" + uuid
                if st.button("查看详情", key=detail_key):
                    go_to_detail(uuid)
    else:
        if search_button:
            st.warning("未找到匹配的诗词，请尝试其他搜索条件。")


def show_detail_page():
    if not st.session_state.selected_uuid:
        st.warning("请先搜索并选择一首诗词")
        if st.button("返回搜索"):
            go_to_search()
        return
    
    poem = poetry_manager.get_poem_by_uuid(st.session_state.selected_uuid)
    if not poem:
        st.warning("无法找到该诗词")
        if st.button("返回搜索"):
            go_to_search()
        return
    
    if st.button("返回搜索"):
        go_to_search()
    
    st.header(poem.get('title', '无题'))
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("作者", poem.get('author', '未知'))
    with col2:
        st.metric("朝代", poem.get('dynasty', '未知'))
    with col3:
        collection_info = poem.get('collection_info', {})
        if isinstance(collection_info, dict):
            st.metric("出处", collection_info.get('collection', '未知'))
        else:
            st.metric("出处", "未知")
    
    st.subheader("正文")
    content = poem.get('content', '')
    st.code(content)
    
    collection_info = poem.get('collection_info', {})
    if isinstance(collection_info, dict) and collection_info:
        st.subheader("出处详情")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.write("**总集:** " + collection_info.get('collection', '未知'))
        with col2:
            st.write("**卷:** " + collection_info.get('volume', '未知'))
        with col3:
            st.write("**篇:** " + collection_info.get('section', '未知'))
    
    st.subheader("相关标签")
    tags = []
    tags.append("朝代: " + poem.get('dynasty', '未知'))
    tags.append("作者: " + poem.get('author', '未知'))
    if isinstance(collection_info, dict):
        tags.append("出处: " + collection_info.get('collection', '未知'))
    
    tag_cols = st.columns(len(tags))
    for i, tag in enumerate(tags):
        tag_cols[i].info(tag)
    
    author_poems = poetry_manager.get_poems_by_author(
        poem.get('author', ''),
        exclude_uuid=poem.get('uuid', ''),
        limit=5
    )
    
    if author_poems:
        st.subheader("同作者其他作品 (" + poem.get('author', '未知') + ")")
        for p in author_poems:
            p_uuid = p.get('uuid', '')
            with st.expander(p.get('title', '无题')):
                st.markdown("**朝代:** " + p.get('dynasty', '未知'))
                content_p = p.get('content', '')
                lines_p = content_p.split('\n')[:3]
                preview_p = '\n'.join(lines_p)
                if len(content_p) > len(preview_p):
                    preview_p += '\n...'
                st.code(preview_p)
                auth_detail_key = "auth_detail_" + p_uuid
                if st.button("查看详情", key=auth_detail_key):
                    go_to_detail(p_uuid)
    
    similar_poems = poetry_manager.get_similar_poems(poem, limit=5)
    
    if similar_poems:
        st.subheader("相似诗词推荐")
        for p in similar_poems:
            p_uuid = p.get('uuid', '')
            exp_title = p.get('title', '无题') + " - " + p.get('author', '未知')
            with st.expander(exp_title):
                col_a, col_b = st.columns(2)
                with col_a:
                    st.markdown("**作者:** " + p.get('author', '未知'))
                with col_b:
                    st.markdown("**朝代:** " + p.get('dynasty', '未知'))
                content_p = p.get('content', '')
                lines_p = content_p.split('\n')[:3]
                preview_p = '\n'.join(lines_p)
                if len(content_p) > len(preview_p):
                    preview_p += '\n...'
                st.code(preview_p)
                sim_detail_key = "sim_detail_" + p_uuid
                if st.button("查看详情", key=sim_detail_key):
                    go_to_detail(p_uuid)


def show_poem_game_page():
    st.header("诗词接龙")
    
    game_mode = st.radio("选择游戏模式", ["自动接下一句", "首尾字接龙"])
    
    if game_mode == "自动接下一句":
        st.markdown("""
        **玩法说明：**
        - 输入一句诗词，系统会自动查找下一句
        - 支持从任意诗句开始
        - 示例：输入"床前明月光"，系统会返回"疑是地上霜"
        """)
        
        user_input = st.text_input("输入一句诗词", value=st.session_state.game_input)
        
        col1, col2 = st.columns([1, 4])
        with col1:
            submit_button = st.button("接下一句")
        
        with col2:
            st.markdown("**提示：** 试试输入「床前明月光」、「窈窕淑女」、「关关雎鸠」等")
        
        if submit_button:
            if user_input:
                result = poetry_manager.get_next_line(user_input)
                if result:
                    next_line, poem, line_idx = result
                    st.success("找到了！")
                    
                    col_a, col_b = st.columns(2)
                    with col_a:
                        st.markdown("**上一句:**")
                        st.info(user_input)
                    with col_b:
                        st.markdown("**下一句:**")
                        st.success(next_line)
                    
                    with st.expander("查看完整诗词"):
                        st.markdown("**标题:** " + poem.get('title', '无题'))
                        st.markdown("**作者:** " + poem.get('author', '未知'))
                        st.markdown("**朝代:** " + poem.get('dynasty', '未知'))
                        st.code(poem.get('content', ''))
                else:
                    found_poems = poetry_manager.find_poem_with_line(user_input)
                    if found_poems:
                        st.warning("找到包含这句诗的作品，但它是最后一句，没有下一句。")
                        for fp in found_poems:
                            poem = fp.get('poem', {})
                            with st.expander(poem.get('title', '无题')):
                                st.markdown("**作者:** " + poem.get('author', '未知'))
                                st.markdown("**朝代:** " + poem.get('dynasty', '未知'))
                                st.code(poem.get('content', ''))
                    else:
                        st.warning("未能找到对应的诗词，请尝试其他诗句。")
            else:
                st.error("请输入一句诗词")
    
    else:
        st.markdown("""
        **玩法说明：**
        - 输入一句诗词，系统会查找以该句最后一字开头的其他诗句
        - 支持诗词接龙游戏
        """)
        
        user_input = st.text_input("输入一句诗词", value=st.session_state.game_input)
        
        if st.button("开始接龙"):
            if user_input:
                clean_input = user_input.strip()
                if len(clean_input) > 0:
                    last_char = clean_input[-1]
                    
                    results = poetry_manager.continue_poem_by_character(last_char, limit=20)
                    
                    if results:
                        st.success("找到 " + str(len(results)) + " 句以「" + last_char + "」开头的诗句！")
                        
                        st.markdown("**你的诗句:** " + clean_input)
                        st.markdown("**接龙字:** 「" + last_char + "」")
                        
                        st.subheader("可以接的诗句:")
                        
                        for i, result in enumerate(results[:10]):
                            poem = result.get('poem', {})
                            line = result.get('line', '')
                            full_line = result.get('full_line', line)
                            
                            with st.expander(str(i+1) + ". " + full_line):
                                col_a, col_b, col_c = st.columns(3)
                                with col_a:
                                    st.markdown("**标题:** " + poem.get('title', '无题'))
                                with col_b:
                                    st.markdown("**作者:** " + poem.get('author', '未知'))
                                with col_c:
                                    st.markdown("**朝代:** " + poem.get('dynasty', '未知'))
                                
                                content = poem.get('content', '')
                                lines = content.split('\n')[:5]
                                preview = '\n'.join(lines)
                                if len(content) > len(preview):
                                    preview += '\n...'
                                st.code(preview)
                    else:
                        st.warning("未能找到以「" + last_char + "」开头的诗句，请尝试其他句子。")
                else:
                    st.error("请输入有效的诗句")
            else:
                st.error("请输入一句诗词")
    
    st.markdown("---")
    st.subheader("示例诗句")
    example_poems = [
        "关关雎鸠",
        "窈窕淑女",
        "床前明月光",
        "床前看月光",
        "疑是地上霜",
        "春眠不觉晓"
    ]
    
    cols = st.columns(3)
    for i, poem in enumerate(example_poems):
        if cols[i % 3].button(poem, key="example_" + str(i)):
            st.session_state.game_input = poem


def show_analysis_page():
    st.header("诗词数据分析")
    
    analysis_type = st.radio("选择分析类型", ["朝代分布", "作者排行"])
    
    if analysis_type == "朝代分布":
        st.subheader("各朝代诗词数量分布")
        
        dynasty_stats = poetry_manager.get_dynasty_stats()
        
        if dynasty_stats:
            sorted_dynasties = dict(sorted(dynasty_stats.items(), key=lambda x: x[1], reverse=True))
            
            fig, ax = plt.subplots(figsize=(12, 8))
            
            dynasties = list(sorted_dynasties.keys())
            counts = list(sorted_dynasties.values())
            
            colors = plt.cm.Paired(range(len(dynasties)))
            bars = ax.barh(dynasties, counts, color=colors)
            
            ax.set_xlabel('诗词数量', fontsize=14)
            ax.set_ylabel('朝代', fontsize=14)
            ax.set_title('各朝代诗词数量分布', fontsize=18, fontweight='bold')
            ax.invert_yaxis()
            
            for bar in bars:
                width = bar.get_width()
                ax.text(width, bar.get_y() + bar.get_height()/2,
                       str(int(width)),
                       va='center', fontsize=10)
            
            plt.tight_layout()
            st.pyplot(fig)
            
            fig2, ax2 = plt.subplots(figsize=(10, 10))
            
            small_threshold = sum(counts) * 0.01
            main_dynasties = {k: v for k, v in sorted_dynasties.items() if v >= small_threshold}
            others = sum(v for v in sorted_dynasties.values() if v < small_threshold)
            if others > 0:
                main_dynasties['其他'] = others
            
            labels = list(main_dynasties.keys())
            sizes = list(main_dynasties.values())
            colors = plt.cm.Set3(range(len(labels)))
            
            wedges, texts, autotexts = ax2.pie(
                sizes,
                labels=labels,
                autopct='%1.1f%%',
                colors=colors,
                startangle=90,
                textprops={'fontsize': 12}
            )
            ax2.set_title('朝代诗词数量占比', fontsize=16, fontweight='bold')
            plt.tight_layout()
            st.pyplot(fig2)
        else:
            st.warning("暂无数据")
    
    else:
        st.subheader("作者作品数量排行")
        
        author_stats = poetry_manager.get_author_stats(limit=30)
        
        if author_stats:
            sorted_authors = dict(sorted(author_stats.items(), key=lambda x: x[1], reverse=True))
            
            fig, ax = plt.subplots(figsize=(14, 10))
            
            authors = list(sorted_authors.keys())
            counts = list(sorted_authors.values())
            
            colors = plt.cm.tab20(range(len(authors)))
            bars = ax.barh(authors, counts, color=colors)
            
            ax.set_xlabel('作品数量', fontsize=14)
            ax.set_ylabel('作者', fontsize=14)
            ax.set_title('作者作品数量排行 (Top 30)', fontsize=18, fontweight='bold')
            ax.invert_yaxis()
            
            for bar in bars:
                width = bar.get_width()
                ax.text(width, bar.get_y() + bar.get_height()/2,
                       str(int(width)),
                       va='center', fontsize=10)
            
            plt.tight_layout()
            st.pyplot(fig)
            
            st.subheader("详细数据")
            col1, col2, col3 = st.columns(3)
            for i, (author, count) in enumerate(sorted_authors.items()):
                metric_text = "#" + str(i+1) + " " + author
                if i % 3 == 0:
                    col1.metric(metric_text, str(count) + " 首")
                elif i % 3 == 1:
                    col2.metric(metric_text, str(count) + " 首")
                else:
                    col3.metric(metric_text, str(count) + " 首")
        else:
            st.warning("暂无数据")


def main():
    st.set_page_config(
        page_title="诗歌总集",
        page_icon="📜",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    init_session()
    
    st.title("诗歌总集")
    st.markdown("---")
    
    with st.sidebar:
        st.header("导航")
        
        page_options = ["搜索", "详情", "诗词接龙", "数据分析"]
        
        if st.session_state.show_detail:
            default_index = 1
        else:
            default_index = 0
        
        page = st.radio("选择功能", page_options, index=default_index)
        
        if page == "详情" and not st.session_state.show_detail:
            st.session_state.show_detail = True
        elif page != "详情" and st.session_state.show_detail:
            st.session_state.show_detail = False
            if page == "搜索":
                st.session_state.selected_uuid = None
        
        st.markdown("---")
        st.markdown("""
        **数据统计**
        - 诗词总数: """ + str(len(poetry_manager.poems)) + """
        - 朝代数: """ + str(len(poetry_manager.poems_by_dynasty)) + """
        - 作者数: """ + str(len(poetry_manager.poems_by_author)) + """
        """)
    
    if st.session_state.show_detail:
        show_detail_page()
    else:
        if page == "搜索":
            show_search_page()
        elif page == "诗词接龙":
            show_poem_game_page()
        elif page == "数据分析":
            show_analysis_page()
        elif page == "详情":
            show_detail_page()


if __name__ == "__main__":
    main()

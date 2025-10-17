import arxiv
from data_source import *
from survey_generator import *
from langchain.prompts import PromptTemplate

# arxivapi = ArxivAPI()
# print(arxivapi.get_citation_count("1706.03762", "OpenAlex"))
# print(arxivapi.get_citation_count("2203.10314", "OpenAlex"))
# print(arxivapi.get_citation_count("1706.03762", "OpenCitations"))
# print(arxivapi.get_citation_count("1706.03762", "CrossRef"))
# print(arxivapi.get_citation_count("1706.03762", "SemanticScholar"))

# client = arxiv.Client()
# 按时间降序，最新论文优先
# sort_by=arxiv.SortCriterion.SubmittedDate,
# sort_order=arxiv.SortOrder.Descending
# search = arxiv.Search(
#     query="Faster Cascades via Speculative Decoding",
#     max_results=1,
#     # 按相关度排序
#     sort_by=arxiv.SortCriterion.Relevance  
# )

# result = next(client.results(search))
# # html_url = f"https://arxiv.org/html/{arxiv_id}"  # HTML 展示页面
# print(result.title)
# print(result.authors)
# print(result.summary)
# print(result.pdf_url)
# print(result.published.isoformat())
# print(result.get_short_id())

generator = SurveyGenerator(DataSource.ARXIV)
generator.setup_llm()

optimize_prompt = PromptTemplate(
    input_variables=["query"],
    template= """你是一个专业的对于arXiv论文搜索专家。请将以下搜索关键词优化为更专业、更精确的学术搜索词，以便在arXiv中检索相关论文。

原始搜索关键词: {query}

请遵循以下要求：：
1. 使用该领域常见的专业术语、标准表达方式。
2. 优先使用 ti（title）和 abs（abstract）字段，避免过度使用 all 字段，除非必要。
3. 使用恰当的布尔运算符（AND、OR），通常不超过 3 个关键词组合。
4. 保持简洁准确，尽量去除冗余词汇。
5. 保持英文表达，不进行翻译
6. 如果原始关键词已经专业，可以微调或保持不变。
7. 返回格式应为单行字符串，如：type1:keyword1 EXP type2:keyword3 EXP type3:keyword3
8. 不要输出任何解释或额外内容。

优化后的搜索字符串:
"""
)

optimize_chain = LLMChain(
    llm=generator.llm_adapter,
    prompt=optimize_prompt
)

result = optimize_chain.invoke({"query": "JailBreak Defense"})
print(result['text'])

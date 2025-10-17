import re
import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import traceback
from datetime import datetime, timedelta

import requests
import arxiv
from github import Github


GIT_TOKEN = ""
DS_API = ""


class DataSource(Enum):
    ARXIV = "arxiv"
    PWC = "paper_with_code"


@dataclass
class PaperData:
    """论文相关数据"""
    title: str
    authors: List[str]
    summary: str

    arxiv_id: str
    html_url:str = None
    pdf_url: Optional[str] = None
    published: Optional[str] = None
    arxiv_comment: Optional[str] = None

    citation: Optional[int] = None

    """github_info
    "language":
    "stars": 
    "forks": 
    "topics":
    "readme":
    """
    github_url: Optional[str] = None
    github_info: Optional[Dict] = None
    
    # Paper with Code 相关
    code_info: Optional[Dict] = None
    dataset_info: Optional[Dict] = None
    metrics: Optional[Dict] = None

    """paper_content
    "方法名称": "",
    "创新点": "",
    "数据集": "",
    "实验结果": "",
    """
    paper_content: Dict[str, Any] = None

    """paper_quality
    "创新性": 评分数字(如5)
    "技术深度": 评分数字
    "实验严谨性": 评分数字
    "影响力": 评分数字
    "代码质量": 评分数字
    "写作质量": 评分数字
    "综合评分": 评分数字
    "评估理由": 字符串，说明各项评分的依据
    """
    paper_quality: Dict[str, Any] = None

    # in_detail 决定是详细信息还是粗略信息
    def to_prompt_string(self, in_detail: bool = 1) -> str:
        """将PaperData转换为适合提示词使用的格式化字符串"""
        res = f"论文题目：{self.title}"
        
        if self.authors:
            author_str = ", ".join(self.authors)
            res+= f"\n作者{author_str}"
        
        if self.published:
            res+= f"\n发表时间：{self.published}"
            
        if self.html_url:
            res+= f"\n网页链接：{self.html_url}"
        
        # if self.summary:
        #     res+= f"\n摘要：{self.summary}"

        if self.github_url:
            res+= f"\nGitHub 链接：{self.github_url}"
        
        if in_detail:
            # GitHub信息
            if self.github_info:
                if self.github_info["readme"]:
                    res+= f"\nGitHub ReadMe：{self.github_info['readme']}"
            
            # 论文内容总结
            if self.paper_content:
                res+= "\n论文内容总结\n"
                for key, value in self.paper_content.items():
                    if value is not None and value != "解析失败":
                        res+= f"{key}：{value}  "
            
            # 质量评估
            if self.paper_quality:
                res+= f"\n综合评分：{self.paper_quality['综合评分']}  评估理由：{self.paper_quality['评估理由']}"
        
        return res
    

    def to_dict(self) -> Dict[str, Any]:
        return {
            'title': self.title,
            'authors': self.authors,
            'summary': self.summary,
            'arxiv_id': self.arxiv_id,
            'html_url': self.html_url,
            'pdf_url': self.pdf_url,
            'published': self.published,
            'arxiv_comment': self.arxiv_comment,
            'citation': self.citation,
            'github_url': self.github_url,
            'github_info': self.github_info,
            'code_info': self.code_info,
            'dataset_info': self.dataset_info,
            'metrics': self.metrics,
            'paper_content': self.paper_content,
            'paper_quality': self.paper_quality
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PaperData':
        return cls(
            title=data.get('title', ''),
            authors=data.get('authors', []),
            summary=data.get('summary', ''),
            arxiv_id=data.get('arxiv_id', ''),
            html_url=data.get('html_url'),
            pdf_url=data.get('pdf_url'),
            published=data.get('published'),
            arxiv_comment=data.get('arxiv_comment'),
            citation=data.get('citation'),
            github_url=data.get('github_url'),
            github_info=data.get('github_info'),
            code_info=data.get('code_info'),
            dataset_info=data.get('dataset_info'),
            metrics=data.get('metrics'),
            paper_content=data.get('paper_content'),
            paper_quality=data.get('paper_quality')
        )
    

class ArxivAPI():
    """ArXiv (+github) 数据源"""
    dataSource = "arxiv"

    def get_citation_count(self, arxiv_id: str, api_name: str = "OpenAlex") -> int:
        """根据 arXiv ID 调用 API 获取论文引用量。"""

        # OpenAlex , attention is all you need 58511, 但是大多数 arxiv 论文还是找不到
        # OpenCitations 明显引用偏少，attention is all you need 9980
        # CrossRef 数据不全，引用量经常为空
        # SemanticScholar 不稳定
        citation_api = {
            "OpenAlex": f"https://api.openalex.org/works/https://doi.org/10.48550/arXiv.{arxiv_id}",
            "OpenCitations": f"https://opencitations.net/index/api/v1/citation-count/10.48550/arXiv.{arxiv_id}",
            "CrossRef": f"https://api.crossref.org/works/10.48550/arXiv.{arxiv_id}",
            "SemanticScholar": f"https://api.semanticscholar.org/graph/v1/paper/ARXIV:{arxiv_id}?fields=title,citationCount",
        }

        headers = {
            'User-Agent': 'Academic Survey Generator (contact@example.com)',
            'Accept': 'application/json'
        }
        
        if api_name == "OpenAlex":
            url = citation_api["OpenAlex"]
            try:
                response = requests.get(url, headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    return data.get('cited_by_count')
                
                elif response.status_code == 404:
                    print(f"论文 {arxiv_id} 在 OpenAlex 中未找到")
                else:
                    print(f"{arxiv_id}: OpenAlex 请求失败，状态码：{response.status_code}")
            except Exception as e:
                print(f"{arxiv_id}: OpenAlex 请求异常: {e}")


        if api_name == "OpenCitations":
            url = citation_api["OpenCitations"]
            try:
                response = requests.get(url, headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    if data and len(data) > 0:
                        return data[0].get('count')
                
                elif response.status_code == 404:
                    print(f"论文 {arxiv_id} 在 OpenCitations 中未找到")
                else:
                    print(f"{arxiv_id}: OpenCitations API 请求失败，状态码: {response.status_code}")
            except Exception as e:
                print(f"{arxiv_id}: OpenCitations API 请求异常: {e}")


        if api_name == "CrossRef":
            url = citation_api["CrossRef"]
            try:
                response = requests.get(url, headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    work = data.get('message', {})
                    return work.get('is-referenced-by-count')
                
                elif response.status_code == 404:
                    print(f"论文 {arxiv_id} 在 CrossRef 中未找到")
                else:
                    print(f"{arxiv_id}: CrossRef API 请求失败，状态码: {response.status_code}")
            except Exception as e:
                print(f"{arxiv_id}: CrossRef API 请求异常: {e}")


        if api_name == "SemanticScholar":        
            url = citation_api["SemanticScholar"]
            try:
                response = requests.get(url, headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    return data.get("citationCount")
                
                elif response.status_code == 404:
                    print(f"论文 {arxiv_id} 在 SemanticScholar 中未找到")
                else:
                    print(f"{arxiv_id}: SemanticScholar API 请求失败，状态码: {response.status_code}")
            except Exception as e:
                print(f"{arxiv_id}: SemanticScholar API 请求异常: {e}")

        return None

    def search_papers_with_citation(self, query: str, max_results: int = 10, years_back = 3) -> List[PaperData]:
        """从ArXiv搜索论文, 综合考虑论文引用，但是获取引用的 API 不稳定，因此效果不好"""
        client = arxiv.Client()

        # 构建时间范围查询
        current_date = datetime.now()
        start_date = current_date - timedelta(days=365 * years_back)
        
        # 格式化日期为ArXiv API格式 (YYYYMMDDHHMM)
        start_date_str = start_date.strftime("%Y%m%d") + "0600"
        current_date_str = current_date.strftime("%Y%m%d") + "0600"
        
        advanced_query = f"{query} AND submittedDate:[{start_date_str} TO {current_date_str}]"
        
        search = arxiv.Search(
            query=advanced_query,
            max_results=int(max_results*1.5),
            # 按相关度排序
            sort_by=arxiv.SortCriterion.Relevance  
        )
      
        
        res = []
        for result in client.results(search):
            paper = PaperData(
                title=result.title,
                authors=[author.name for author in result.authors],
                summary=result.summary,
                arxiv_id=result.get_short_id(),
                pdf_url=result.pdf_url,
                published=result.published.isoformat() if result.published else None,
                arxiv_comment=result.comment
            )
            # 查询 Semantic Scholar API 获取引用量
            paper.citation = self.get_citation_count(paper.arxiv_id)
            res.append(paper)

        # 根据引用数排序筛选
        res.sort(key=lambda p: p.citation if p.citation is not None else 0, reverse=True)
        res = res[:max_results]

        papers = []
        for paper in res:
            # HTML 展示页面
            paper.html_url = f"https://arxiv.org/html/{paper.arxiv_id}"
            papers.append(self.enrich_paper_data(paper))
        
        return papers
    
    
    def search_papers(self, query: str, max_results: int = 10, years_back = 3) -> List[PaperData]:
        """从ArXiv搜索论文"""
        client = arxiv.Client()

        # 构建时间范围查询
        current_date = datetime.now()
        start_date = current_date - timedelta(days=365 * years_back)
        
        # 格式化日期为ArXiv API格式 (YYYYMMDDHHMM)
        start_date_str = start_date.strftime("%Y%m%d") + "0600"
        current_date_str = current_date.strftime("%Y%m%d") + "0600"
        
        advanced_query = f"{query} AND submittedDate:[{start_date_str} TO {current_date_str}]"
        print(f"增强后的检索词为：{advanced_query}")

        search = arxiv.Search(
            query=advanced_query,
            max_results=max_results,
            # 按相关度排序
            sort_by=arxiv.SortCriterion.Relevance  
        )
      
        papers = []

        for result in client.results(search):
            paper = PaperData(
                title=result.title,
                authors=[author.name for author in result.authors],
                summary=result.summary,
                arxiv_id=result.get_short_id(),
                pdf_url=result.pdf_url,
                published=result.published.isoformat() if result.published else None,
                arxiv_comment=result.comment
            )
            # HTML 展示页面
            paper.html_url = f"https://arxiv.org/html/{paper.arxiv_id}"
            papers.append(self.enrich_paper_data(paper))

        return papers
    
    
    def getGiLinks(self, text: str) -> List[str]:
        """提取摘要中的 GitHub 链接"""
        pattern = r'https://github\.com/[a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+'
        return re.findall(pattern, text)
    
    def getGitInfo(self, repo_url: str) -> Dict:
        """获取GitHub仓库信息"""
        try:
            g = Github(GIT_TOKEN)
            owner, name = repo_url.split('/')[-2:]
            repo = g.get_repo(f"{owner}/{name}")
            info = {
                "language": repo.language,
                "stars": repo.stargazers_count,
                "forks": repo.forks_count,
                "topics": repo.get_topics(),
                "readme": repo.get_readme().decoded_content.decode("utf-8") if repo.get_readme() else None
            }
            return info
        except Exception as e:
            print(f"获取GitHub信息失败: {e}")
            return {}

    def enrich_paper_data(self, paper: PaperData) -> PaperData:
        """通过GitHub信息丰富论文数据"""
        github_links = self.getGiLinks(f"{paper.summary}  {paper.arxiv_comment}")
        if github_links:
            paper.github_url = github_links[0]
            paper.github_info = self.getGitInfo(paper.github_url)
        return paper
    

class PWCAPI():
    """Papers with Code 数据源"""
    dataSource = "PaperWithCode"

    BASE_URL = "https://paperswithcode.com/api/v1"
    
    def __init__(self):
        """初始化PWCAPI客户端"""
        self.session = requests.Session()
     
    def getRepo(self, paper_id: str) -> Dict:
        """获取论文相关的代码仓库信息""" 
        try:
            url = f"{self.BASE_URL}/papers/{paper_id}/repositories/"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"getRepo 失败: {response.status_code}")
        except Exception as e:
            print(f"getRepo 错误: {e}")
        return {}
    
    def getDatasets(self, paper_id: str) -> Dict:
        """获取论文使用的数据集信息""" 
        try:
            url = f"{self.BASE_URL}/papers/{paper_id}/datasets/"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"getDatasets 失败: {response.status_code}")
        except Exception as e:
            print(f"getDatasets 错误: {e}")
        return {}
    
    def getEvalRes(self, paper_id: str) -> Dict:
        """获取论文的评估结果和性能指标""" 
        try:
            url = f"{self.BASE_URL}/papers/{paper_id}/results/"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"getEvalRes 失败: {response.status_code}")
        except Exception as e:
            print(f"getEvalRes 错误: {e}")
        return {}
    


    def search_papers(self, query: str, max_results: int = 10) -> List[PaperData]:
        """从Papers with Code搜索论文""" 
        try:
            # 搜索论文
            search_url = f"{self.BASE_URL}/papers/"
            pages = max_results // 10 + 1
            params = {
                "q": query, 
                "items_per_page": 10, # 每页返回 10 个
                "page": pages,    # 页码
                "ordering": "-stars"  # 按星标数降序排列
            }
            
            response = self.session.get(search_url, params=params, timeout=15)
            if response.status_code != 200:
                print(f"Papers with Code API请求失败: {response.status_code} - {response.text}")
                return []
            
            data = response.json()
            papers = []
            
            for item in data.get("results", []):
                paper = PaperData(
                    title=item.get("title", ""),
                    authors=item.get("authors", ""),
                    summary=item.get("abstract", ""),
                    pdf_url=item.get("url_pdf"),
                    published=item.get("published"),
                )
                
                # 丰富数据
                paper = self.enrich_paper_data(paper, item.get("id"))
                papers.append(paper)
            
            print(f"从Papers with Code找到 {len(papers)} 篇论文")
            return papers
            
        except Exception as e:
            print(f"search_papers 搜索失败: {e}")
            traceback.print_exc()  # 打印完整的错误堆栈信息
            return []
    
    def enrich_paper_data(self, paper: PaperData, paper_id: Optional[str] = None) -> PaperData:
        """通过Papers with Code API 的一些数据丰富论文信息""" 
        try:
            if paper_id:
                # 获取代码仓库信息
                paper.code_info = self.getRepo(paper_id)
                if paper.code_info.get("results"):
                        for repo in paper.code_info["results"]:
                            if "github.com" in repo.get("url", ""):
                                paper.github_url = repo["url"]
                                break
                # 获取数据集信息
                paper.dataset_info = self.getDatasets(paper_id)
                # 获取评估结果和指标
                paper.metrics = self.getEvalRes(paper_id)
                
        except Exception as e:
            print(f"enrich_paper_data 失败: {e}")
        
        return paper
    

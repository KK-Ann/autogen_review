import re
import json
from typing import List, Dict, Any, Optional

from llama_index.llms.deepseek import DeepSeek
from langchain.llms.base import LLM
from langchain.callbacks.manager import CallbackManagerForLLMRun
from langchain.chains import LLMChain


from data_source import *
from pormpt_manager import PromptManager
from rag import PaperRAG


class DSModel(LLM):
    """DeepSeek langchain 适配器"""
    deepseek_llm: Any
    
    @property
    def _llm_type(self) -> str:
        return "deepseek"
    
    def _call(self, prompt: str, stop: Optional[List[str]] = None, 
            run_manager: Optional[CallbackManagerForLLMRun] = None, **kwargs: Any, ) -> str:
        response = self.deepseek_llm.complete(prompt)
        return response.text


class SurveyGenerator:
    """基于 LangChain 的分阶段递进综述生成"""
    
    def __init__(self, data_source: DataSource = DataSource.ARXIV):
        self.data_source = data_source
        self.dataAPI = ArxivAPI() if data_source == DataSource.ARXIV else PWCAPI()
        self.prompt_manager = PromptManager()
        self.rag = PaperRAG()

        # LangChain组件
        self.llm_adapter = None
        self.chains = {}

    
    def setup_llm(self, api_key: str = DS_API, model: str = "deepseek-chat"):
        """设置 LLM """
        # 配置 DeepSeek
        deepseek_llm = DeepSeek(
            model=model,
            api_key=api_key,
            temperature=0.1
        )

        # 创建 LangChain 适配器
        self.llm_adapter = DSModel(deepseek_llm = deepseek_llm)

        # 设置处理链
        for name, template in self.prompt_manager.templates.items():
            self.chains[name] = LLMChain(
                llm=self.llm_adapter,
                prompt=template
            )

    def setup_rag(self, papers : list[PaperData]):
        self.rag.create_index(papers)


    @staticmethod
    def parse_content_extract(response_text: str) -> Dict[str, str]:
        """解析论文质量评估结果 (content_extract 提示词的 JSON 响应)"""
        try:
            # 直接解析JSON
            if response_text.strip().startswith('{'):
                result = json.loads(response_text.strip())
            else:
                # 如果响应包含其他文本，尝试提取 JSON 部分
                json_match = re.search(r'\{[^{}]*"方法名称"[^{}]*\}', response_text, re.DOTALL)
                if json_match:
                    result = json.loads(json_match.group())
                else:
                    raise ValueError("无法找到有效的JSON格式")
            
            # 验证必需字段并设置默认值
            parsed_result = {
                "方法名称": result.get("方法名称"),
                "创新点": result.get("创新点"),
                "数据集": result.get("数据集"),
                "实验结果": result.get("实验结果")
            }
            
            print("成功解析 content_extract 响应")
            return parsed_result
            
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            print(f"解析 content_extract 响应失败: {e}")
            return {
                "方法名称": "解析失败",
                "主要创新点": "解析失败",
                "使用的数据集": "解析失败",
                "主要实验结果": "解析失败"
            }
    
    @staticmethod
    def parse_quality(response_text: str) -> Dict[str, Any]:
        """解析 quality_analysis 提示词的 JSON 响应"""
        try:
            if response_text.strip().startswith('{'):
                result = json.loads(response_text.strip())
            else:
                json_match = re.search(r'\{[^{}]*"创新性"[^{}]*\}', response_text, re.DOTALL)
                if json_match:
                    result = json.loads(json_match.group())
                else:
                    raise ValueError("无法找到有效的JSON格式")

            parsed_result = {
                "创新性": result.get("创新性"),
                "技术深度": result.get("技术深度"),
                "实验严谨性": result.get("实验严谨性"),
                "影响力": result.get("影响力"),
                "代码质量": result.get("代码质量"),
                "写作质量": result.get("写作质量"),
                "综合评分": result.get("综合评分"),
                "评估理由": result.get("评估理由")
            }
            
            print("成功解析 quality_analysis 响应")
            return parsed_result
            
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            print(f"解析 quality_analysis 响应失败: {e}")
            return {
                "创新性": "解析失败",
                "技术深度": "解析失败",
                "实验严谨性": "解析失败",
                "影响力": "解析失败",
                "代码质量": "解析失败",
                "写作质量": "解析失败",
                "综合评分": "解析失败",
                "评估理由": "解析失败"
            }


    def search_and_preprocess(self, query: str, max_results: int = 10) -> List[PaperData]:
        """搜索论文并进行预处理, 查询增强->论文检索->内容分析->质量评估"""
        print(f"使用 {self.data_source.value} 搜索论文...")
        
        # 搜索论文
        query_pro = self.chains["query_optimize"].invoke({"query": query})['text']

        papers = self.dataAPI.search_papers(query_pro, max_results)
        # papers = self.dataAPI.search_papers_with_citation(query, max_results)
        print(f"找到 {len(papers)} 篇论文")

        print(f"开始预处理。")
        
        i = 1
        for paper in papers:
            print(f"==========paper {i}==========")
            i += 1
            # 1. 提取论文内容
            paper_data = f"""标题：{paper.title}
作者：{paper.authors}
摘要：{paper.summary}
发表时间：{paper.published}
网页链接：{paper.html_url}
PDF 链接：{paper.pdf_url}
GitHub 链接：{paper.github_url}"""
            print(f"{paper.title}")

            response = self.chains["content_extract"].invoke({"paper_data": paper_data})
            paper_content = self.parse_content_extract(response["text"])
            paper.paper_content = paper_content
            
            # 2. 进行论文评分
            paper_content_str = f"""方法名称：{paper_content["方法名称"]}
创新点：{paper_content["创新点"]}
数据集：{paper_content["数据集"]}
实验结果：{paper_content["实验结果"]}"""
            
            response = self.chains["quality_analysis"].invoke({"paper_data": paper_data, "paper_content": paper_content_str})

            paper.paper_quality = self.parse_quality(response["text"])

            if(paper.paper_quality["综合评分"] < 7):
                print(f"score {paper.paper_quality['综合评分']}, 舍弃")
                papers.remove(paper)
            else:
                print(f"score {paper.paper_quality['综合评分']}, 保留")

        print("预处理结束。")
        return papers
    
    
    def generate_survey(self, topic : str, papers : list[PaperData], max_paper_num: int = 60) -> str:
        """
            分析论文演进并生成综述，stage 3, 4 and 5
            模型的输入长度也有限制，目前的模型是 65536 tokens，而有时候比如搜索论文为 70 篇，
            质量评估后剩余 66 篇，封装所有论文信息会超出 token 限制，因此要用 max_paper_num 进一步限制。
        """

        papers_data = ""
        papers_info = ""

        i = 1
        for paper in papers:
            if i == max_paper_num + 1:
                break
            papers_data += f"==========论文{i}==========\n"
            papers_info += f"==========论文{i}==========\n"
            i += 1
            papers_data += f"{paper.to_prompt_string(0)}\n"
            papers_info += f"{paper.to_prompt_string()}\n"
        
        print("开始生成 references")
        response = self.chains["references"].invoke({"topic": topic, "papers_data": papers_data})
        papers_references = response['text']
        print("references 成功响应")


        print("开始进行 evolution_analysis")
        response = self.chains["evolution_analysis"].invoke({"topic": topic, "papers_info": papers_info})
        papers_evolution = response['text']
        print("evolution_analysis 成功响应")


        print(f"开始进行{topic}综述生成")
        response = self.chains["final_survey"].invoke({"topic": topic, "papers_info": papers_info, 
                                                       "papers_evolution": papers_evolution, "references": papers_references})
        papers_survey = response['text']

        print("综述生成成功")
        return papers_references, papers_evolution, papers_survey
    
    def generate_poster(self, survey : str) -> str:
        response = self.chains["poster"].invoke({"survey": survey})


        # print(f"已保存 {len(papers)} 篇论文数据到: {file_path}")
        return response["text"]

    def generate_graph(self, topic : str, papers : list[PaperData], survey : str) -> str:
        papers_data = ""
        
        i = 1
        for paper in papers:
            papers_data += f"Paper {i} | 标题：{paper.title} | 发表时间：{paper.published} | 网页链接：{paper.html_url}\n"
            i += 1

        response = self.chains["gen_graph"].invoke({"topic": topic, "papers_data": papers_data, "survey": survey})
        
        return response["text"]


    def generate_QA(self, query: str) -> str:
        context = self.rag.query_relevant_context(query)
        print(context)
        response = self.chains["QA_Assistant"].invoke({"context": context, "query": query})
        
        return response["text"]


    def save_papers(self, topic: str, papers: List[PaperData], file_path: str, encoding: str='utf-8'):
        """保存论文数据"""
        # 转换为字典列表
        papers_data = [paper.to_dict() for paper in papers]
        # 添加元数据
        output_data = {
            'metadata': {
                'total_papers': len(papers),
                'topic': topic,
            },
            'papers': papers_data
        }
            
        with open(file_path, 'w', encoding = encoding) as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        
        print(f"已保存 {len(papers)} 篇论文数据到: {file_path}")

    def load_papers(self, file_path: str, encoding: str = 'utf-8') -> List['PaperData']:

        try:  
            with open(file_path, 'r', encoding=encoding) as f:
                data = json.load(f)
            
            papers_data = data['papers']
            metadata = data['metadata']
            print(f"加载了 {metadata.get('total_papers', len(papers_data))} 篇论文")
            
            papers = [PaperData.from_dict(paper_dict) for paper_dict in papers_data]
            
            print(f"论文数据已从 {file_path} 加载")
            return papers
        
        except json.JSONDecodeError as e:
            raise json.JSONDecodeError(f"JSON格式错误: {e}", e.doc, e.pos)
        except Exception as e:
            raise IOError(f"加载论文列表失败: {e}")


def save_survey(papers_references, papers_evolution, papers_survey, file_path: str, encoding: str='utf-8'):
    """保存综述到文件"""
    with open(file_path, 'w', encoding = encoding) as f:
        f.write("# 领域技术演进概要分析\n")
        f.write(f"{papers_evolution}\n")
        f.write(f"{papers_survey}\n")
        f.write(papers_references)
    
    print(f"已保存综述到: {file_path}")


        
if __name__ == "__main__":
   
    print("=== Link Start ===")
    print("使用ArXiv + GitHub数据源")

    generator = SurveyGenerator(DataSource.ARXIV)
    generator.setup_llm()

    # topic = "3D Object Detection"
    
    # papers = generator.load_papers("3DOD-52.json")
    # papers_references, papers_evolution, papers_survey = generator.generate_survey(topic, papers)
    # save_survey(papers_references, papers_evolution, papers_survey, "3DOD-survey.md")
    
    # topic = "JailBreak Defense"
    # papers = generator.search_and_preprocess(topic, max_results=70)
    # generator.save_papers(topic, papers, "JailBreak-70.json")
    
    # papers = generator.load_papers("JailBreak-52.json")
    # papers_references, papers_evolution, papers_survey = generator.generate_survey(topic, papers, max_paper_num=50)
    # save_survey(papers_references, papers_evolution, papers_survey, "JailBreak-survey.md")

    # topic = "Reinforcement Learning"
    # papers = generator.search_and_preprocess(topic, max_results=70)
    # generator.save_papers(topic, papers, "RL-70.json")

    # papers = generator.load_papers("RL-44.json")
    # papers_references, papers_evolution, papers_survey = generator.generate_survey(topic, papers)
    # save_survey(papers_references, papers_evolution, papers_survey, "RL-survey.md")

    topic = "LLM Quantization"
    # papers = generator.search_and_preprocess(topic, max_results=70)
    # generator.save_papers(topic, papers, "Quantization-70.json")

    papers = generator.load_papers("../result/Quantization-67.json")
    # papers_references, papers_evolution, papers_survey = generator.generate_survey(topic, papers, 50)
    # save_survey(papers_references, papers_evolution, papers_survey, "Quantization-survey.md")

    generator.setup_rag(papers)
    ans = generator.generate_QA("什么是感知后量化？有哪些经典的感知后量化方法？")
    print(ans)




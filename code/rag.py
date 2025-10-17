from llama_index.core import Document, VectorStoreIndex, Settings
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.retrievers import VectorIndexRetriever
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

from typing import List
from data_source import PaperData



class PaperRAG:
    """论文信息 RAG 系统"""
    
    def __init__(self, embedding_model_path: str = "../BAAI-bge-small-en-v1.5"):
        """初始化RAG系统"""

        # 设置嵌入模型
        self.embed_model = HuggingFaceEmbedding(
            model_name=embedding_model_path,
            trust_remote_code=True
        )  
        # 配置全局设置
        Settings.embed_model = self.embed_model
   
        # 文本分割器
        self.text_splitter = SentenceSplitter(
            chunk_size=1024,
            chunk_overlap=100
        )
        
        self.index = None
    

    def papers_to_documents(self, papers: List[PaperData]) -> List[Document]:
        """将PaperData列表转换为LlamaIndex Document列表"""
        documents = []
        
        for paper in papers:
            # 创建元数据
            metadata = {
                "title": paper.title,
                "arxiv_id": paper.arxiv_id,
                "published": paper.published,
                "html_url": paper.html_url,
                "pdf_url": paper.pdf_url,
                "github_url": paper.github_url,
            }
            
            # 创建Document
            document = Document(
                text = paper.to_prompt_string(),
                metadata = metadata
            )
            
            documents.append(document)
        
        print(f"成功转换 {len(documents)} 篇论文为 Document 格式")
        return documents
    

    def create_index(self, papers: List[PaperData]):
        """创建索引"""

        documents = self.papers_to_documents(papers)
        
        # 构建索引
        self.index = VectorStoreIndex.from_documents(
            documents,
            transformations=[self.text_splitter]
        )
        print("成功创建索引，rag 启动成功")
   
    
    def query_relevant_context(self, query: str, similarity_top_k: int = 10) -> str:
        """查询 RAG 中与 query 相关的上下文"""
        if not self.index:
            raise ValueError("请先搜索论文并构建索引")
            
        # 使用 LlamaIndex 检索相关文档
        retriever = VectorIndexRetriever(index=self.index, similarity_top_k=similarity_top_k)
        nodes = retriever.retrieve(query)

        # 准备上下文
        context = "\n\n".join([node.text for node in nodes])

        return context
    

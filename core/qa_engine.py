# 预设问答引擎
"""
本地问答引擎 - 基于预设问答对
支持JSON文件存储问答数据
"""
import json
import os
import difflib
from loguru import logger
from core.ollama_client import OllamaClient

class QAResponseEngine:
    def __init__(self, config):
        self.config = config
        self.qa_data = {}
        self.default_response = "抱歉，我还没学会怎么回答这个问题。"
        self.ollama = OllamaClient(config)
        self.load_qa_data()
    
    def load_qa_data(self):
        """从JSON文件加载问答数据"""
        if not os.path.exists(self.config.QA_DATA_FILE):
            logger.warning(f"问答文件不存在: {self.config.QA_DATA_FILE}")
            self._create_default_qa()
            return
        
        try:
            with open(self.config.QA_DATA_FILE, 'r', encoding='utf-8') as f:
                self.qa_data = json.load(f)
            logger.info(f"成功加载 {len(self.qa_data)} 个问答对")
        except Exception as e:
            logger.error(f"加载问答数据失败: {e}")
            self._create_default_qa()
    
    def _create_default_qa(self):
        """创建默认问答数据"""
        self.qa_data = {
            "你是谁": "我是你的本地语音助手，完全离线运行，保护你的隐私。",
            "你好": "你好！很高兴见到你！",
            "今天天气怎么样": "抱歉，我是离线助手，无法获取实时天气信息。",
            "现在几点": "我是离线助手，无法获取当前时间，请查看你的设备。",
            "你会做什么": "我可以回答预设的问题、播放音乐、提醒事项等，具体功能取决于你的配置。",
            "谢谢": "不客气，很高兴能帮到你！",
            "再见": "再见！期待下次对话！"
        }
        self.save_qa_data()
        logger.info("已创建默认问答数据")
    
    def save_qa_data(self):
        """保存问答数据到文件"""
        try:
            with open(self.config.QA_DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.qa_data, f, ensure_ascii=False, indent=2)
            logger.info("问答数据保存成功")
        except Exception as e:
            logger.error(f"保存问答数据失败: {e}")
    
    def get_answer(self, question):
        """
        根据问题获取答案
        使用模糊匹配找到最相似的问题
        """
        if not question:
            return self.default_response
        
        # 完全匹配
        if question in self.qa_data:
            logger.info(f"完全匹配: {question}")
            return self.qa_data[question]
        
        # 模糊匹配
        questions = list(self.qa_data.keys())
        if questions:
            matches = difflib.get_close_matches(question, questions, n=1, cutoff=0.6)
            if matches:
                matched_q = matches[0]
                logger.info(f"模糊匹配: '{question}' -> '{matched_q}'")
                return self.qa_data[matched_q]
        
        # 无匹配，调用Ollama（添加简短回答提示）
        logger.info(f"无匹配问题，调用Ollama: {question}")
        optimized_prompt = f"{question}\n\n请用50字以内的中文回答，纯文本格式，不包含Markdown等特殊字符。"
        ai_response = self.ollama.generate(optimized_prompt, max_tokens=200)
        return ai_response if ai_response else self.default_response
    
    def add_qa_pair(self, question, answer):
        """添加新的问答对"""
        if question and answer:
            self.qa_data[question] = answer
            self.save_qa_data()
            logger.info(f"添加问答对: {question}")
            return True
        return False
    
    def remove_qa_pair(self, question):
        """删除问答对"""
        if question in self.qa_data:
            del self.qa_data[question]
            self.save_qa_data()
            logger.info(f"删除问答对: {question}")
            return True
        return False
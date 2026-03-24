import ollama
from loguru import logger
import time

class OllamaClient:
    def __init__(self, config):
        self.model = config.OLLAMA_MODEL_NAME
        self.timeout = config.OLLAMA_TIMEOUT
        self.stream = config.OLLAMA_STREAM
        # 检查本地Ollama服务是否可用
        self._check_local_ollama()
    
    def _check_local_ollama(self):
        """检查本地Ollama服务是否运行"""
        try:
            # 使用 ollama.list() 检查服务
            models = ollama.list()
            # 兼容不同的返回格式
            if hasattr(models, 'models'):
                model_list = models.models
            elif isinstance(models, dict) and 'models' in models:
                model_list = models['models']
            else:
                model_list = []
            
            model_names = []
            for m in model_list:
                if hasattr(m, 'model'):
                    model_names.append(m.model)
                elif isinstance(m, dict):
                    model_names.append(m.get('name', m.get('model', 'unknown')))
            
            logger.info(f"本地Ollama服务正常，可用模型: {model_names}")
        except Exception as e:
            logger.error(f"本地Ollama服务不可用: {e}")
            logger.info("请确保已启动Ollama服务: ollama serve")

    # def generate(self, prompt, max_tokens=150):
    #     start_time = time.time()
    #     try:
    #         # 标准化的消息格式（兼容多轮对话）
    #         messages = [{'role': 'user', 'content': prompt}]
            
    #         # 非流式调用
    #         response = ollama.chat(
    #             model=self.model,
    #             messages=messages,
    #             stream=False,
    #             think=False
    #         )
            
    #         content = response.message.content        
            
    #         elapsed = time.time() - start_time
            
    #         if not content.strip():
    #             logger.warning(f"⚠️ Ollama非流式返回空响应！耗时{elapsed:.2f}秒，原始问题: {prompt[:50]}")
    #             logger.debug(f"完整问题: {prompt}")
    #         else:
    #             logger.info(f"Ollama非流式响应耗时: {elapsed:.2f}秒，返回{len(content)}字符")
            
    #         return content.strip()

    #     except Exception as e:
    #         elapsed = time.time() - start_time
    #         logger.error(f"Ollama调用失败 ({elapsed:.2f}秒): {e}")
    #         return "抱歉，AI服务暂时不可用，请稍后再试。"

    def generate(self, prompt, max_tokens=150):
        start_time = time.time()
        try:
            # 标准化的消息格式（兼容多轮对话）
            messages = [{'role': 'user', 'content': prompt}]
        
            # 流式调用
            stream = ollama.chat(
                model=self.model,
                messages=messages,
                stream=True,
                think=False
            )
            full_content = ""
            chunk_count = 0
            
            for chunk in stream:
                if hasattr(chunk, 'message') and hasattr(chunk.message, 'content'):
                    content_piece = chunk.message.content
                    full_content += content_piece
                    chunk_count += 1
                        
            if not full_content.strip():
                logger.warning(f"⚠️ Ollama流式返回空响应！原始问题: {prompt[:50]}")
                logger.debug(f"完整问题: {prompt}")
            else:
                logger.info(f"返回{len(full_content)}字符，共{chunk_count}个块")
            
            return full_content.strip()

        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"Ollama流式调用失败 ({elapsed:.2f}秒): {e}")
            return "抱歉，AI服务暂时不可用，请稍后再试。"
# 本地Whisper语音识别
"""
本地语音识别模块 - 使用OpenAI Whisper
完全离线运行
"""
import whisper
from loguru import logger
import os
import json
import tempfile
import wave

class LocalWhisperSTT:
    def __init__(self, config):
        self.config = config
        self.model = None
        self._load_model()
        self.hotwords = self._load_hotwords()
    
    def _load_hotwords(self):
        """加载hotwords.json并合并qa_data.json的key"""
        hotwords = set()

        # 加载hotwords.json
        try:
            with open(self.config.HOTWORDS_FILE, 'r', encoding='utf-8') as f:
                hotwords.update(json.load(f))
        except Exception as e:
            logger.warning(f"加载热词文件失败: {e}")

        # 合并qa_data.json的key
        try:
            with open(self.config.QA_DATA_FILE, 'r', encoding='utf-8') as f:
                hotwords.update(json.load(f).keys())
        except Exception as e:
            logger.warning(f"合并QA热词失败: {e}")

        logger.info(f"热词加载完成，共 {len(hotwords)} 个")
        return list(hotwords)
    
    def _load_model(self):
        """加载Whisper模型"""
        logger.info(f"正在加载Whisper模型: {self.config.WHISPER_MODEL_SIZE}")
        try:
            self.model = whisper.load_model(self.config.WHISPER_MODEL_SIZE)
            logger.info("模型加载成功")
        except Exception as e:
            logger.error(f"模型加载失败: {e}")
            raise
    
    def _build_prompt(self):
        """构建提示词，融合热词引导模型识别中文专有名词"""
        # 基础提示词（引导模型识别中文专有名词）
        base_prompt = "以下是普通话的语音识别结果，包含中国地名和大学名称，需要准确识别："
        
        # 融合热词
        if self.hotwords:
            hotwords_prompt = "关键识别词：" + "、".join(self.hotwords)
            base_prompt = f"{base_prompt} {hotwords_prompt}"
        
        return base_prompt

    def transcribe(self, audio_data):
        """
        将音频PCM数据转换为文本
        """
        if self.model is None:
            logger.error("模型未加载")
            return ""
        
        try:
            # 创建临时WAV文件
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                temp_path = tmp_file.name
            
            try:
                # 将PCM数据写入WAV文件
                with wave.open(temp_path, 'wb') as wf:
                    wf.setnchannels(self.config.CHANNELS)
                    wf.setsampwidth(2)  # 16-bit
                    wf.setframerate(self.config.SAMPLE_RATE)
                    wf.writeframes(audio_data)
                
                prompt = self._build_prompt()

                # 使用Whisper进行识别
                logger.info("正在进行语音识别...")
                result = self.model.transcribe(
                    temp_path,
                    language="zh",
                    task="transcribe",
                    fp16=False,
                    initial_prompt=prompt
                )
                
                text = result["text"].strip()
                logger.info(f"识别结果: {text}")
                return text
            finally:
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                
        except Exception as e:
            logger.error(f"语音识别失败: {e}")
            return ""
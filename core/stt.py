# 本地Whisper语音识别
"""
本地语音识别模块 - 使用OpenAI Whisper
完全离线运行
"""
import whisper
from loguru import logger
import os
import tempfile

class LocalWhisperSTT:
    def __init__(self, config):
        self.config = config
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """加载Whisper模型"""
        logger.info(f"正在加载Whisper模型: {self.config.WHISPER_MODEL_SIZE}")
        try:
            self.model = whisper.load_model(self.config.WHISPER_MODEL_SIZE)
            logger.info("模型加载成功")
        except Exception as e:
            logger.error(f"模型加载失败: {e}")
            raise
    
    def transcribe(self, audio_data):
        """
        将音频PCM数据转换为文本
        """
        if self.model is None:
            logger.error("模型未加载")
            return ""
        
        try:
            import wave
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
                
                # 使用Whisper进行识别
                logger.info("正在进行语音识别...")
                result = self.model.transcribe(
                    temp_path,
                    language="zh",
                    task="transcribe",
                    fp16=False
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
    
    def transcribe_file(self, audio_file):
        """从文件识别语音"""
        if self.model is None:
            logger.error("模型未加载")
            return ""
        
        try:
            result = self.model.transcribe(audio_file, language="zh", fp16=False)
            return result["text"].strip()
        except Exception as e:
            logger.error(f"文件识别失败: {e}")
            return ""
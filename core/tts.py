import torch
import torchaudio
from TTS.api import TTS
from loguru import logger
import tempfile
import os
import threading
import time
import re
import numpy as np
import io

class CoquiTTS:
    def __init__(self, config, voice_user="user1"):
        self.config = config
        self.model_path = config.COQUI_MODEL_PATH
        self.use_gpu = config.COQUI_USE_GPU and torch.cuda.is_available()
        self.language = config.COQUI_LANGUAGE
        self.voice_user = voice_user
        
        # 根据用户选择设置声音样本
        self._set_voice_sample(voice_user)

        # 缓存机制
        self._cache = {}
        
        # 初始化TTS模型
        self._init_model()
        
        logger.info(f"Coqui TTS初始化完成，GPU: {self.use_gpu}, 用户: {voice_user}")
    
    def _set_voice_sample(self, voice_user):
        """设置声音样本文件"""
        voice_samples = {
            "default": self.config.DEFAULT_VOICE_SAMPLE,
            "user1": self.config.USER1_VOICE_SAMPLE,
            "user2": self.config.USER2_VOICE_SAMPLE,
            "reference": self.config.REFERENCE_VOICE_SAMPLE
        }
        
        self.voice_sample = voice_samples.get(voice_user, self.config.USER1_VOICE_SAMPLE)
        logger.info(f"设置声音样本: {voice_user} -> {self.voice_sample}")
    
    def _init_model(self):
        """初始化Coqui TTS模型"""
        try:
            logger.info(f"正在加载XTTSv2模型，GPU: {self.use_gpu}...")
             # 抑制不必要的警告
            import warnings
            warnings.filterwarnings("ignore", category=UserWarning, module="TTS.api")
            warnings.filterwarnings("ignore", category=FutureWarning, module="TTS")

            # 设置 PyTorch 加载安全选项
            import torch
            torch.serialization.add_safe_globals([
                'TTS.tts.configs.xtts_config.XttsConfig',
                'TTS.tts.models.xtts.XttsArgs',
                'TTS.tts.models.xtts.Xtts'
            ])
            
            # 直接使用本地模型文件
            model_path = self.model_path
            config_path = os.path.join(model_path, "config.json")
            model_file = os.path.join(model_path, "model.pth")
            
            # 检查模型文件是否存在
            if not os.path.exists(config_path) or not os.path.exists(model_file):
                logger.error(f"模型文件不存在: {model_path}")
                raise FileNotFoundError(f"模型文件不存在: {model_path}")
            
            # 使用本地模型路径初始化
            self.tts = TTS(
                model_path=model_path,
                config_path=config_path,
                gpu=self.use_gpu
            )
            
            logger.info("XTTSv2模型加载完成")
            
            # 检查声音样本文件
            if not os.path.exists(self.voice_sample):
                logger.warning(f"声音样本文件不存在: {self.voice_sample}")
                logger.info("将使用默认声音，建议录制个人声音样本以获得更好效果")
            
        except Exception as e:
            logger.error(f"模型初始化失败: {e}")
            # 尝试使用模型名称加载
            try:
                logger.info("尝试使用模型名称加载...")
                self.tts = TTS(
                    model_name="tts_models/multilingual/multi-dataset/xtts_v2",
                    gpu=self.use_gpu
                )
                logger.info("使用模型名称加载成功")
            except Exception as e2:
                logger.error(f"模型加载完全失败: {e2}")
                raise e
    
    def _get_cache_key(self, text):
        """生成缓存键"""
        return hash(text.strip())
    
    def _smart_split(self, text, max_chars=15):
        """按标点分句，超长句再按逗号切分"""
        chunks = []
        for sent in re.split(r'[。！？!?]', text):
            sent = sent.strip()
            if not sent:
                continue
            if len(sent) <= max_chars:
                chunks.append(sent)
            else:
                chunks.extend(s.strip() for s in re.split(r'[，,、]', sent) if s.strip())
        return chunks


    def synthesize_streaming(self, text):
        """流式合成：逐句生成，每句完成后立即 yield WAV bytes"""
        if not text or not text.strip():
            return

        sentences = self._smart_split(text)
        for i, sentence in enumerate(sentences):
            try:
                if self.voice_sample and os.path.exists(self.voice_sample):
                    audio_result = self.tts.tts(
                        text=sentence,
                        speaker_wav=self.voice_sample,
                        language=self.language
                    )
                else:
                    audio_result = self.tts.tts(
                        text=sentence,
                        speaker="Claribel Dervla",
                        language=self.language
                    )

                audio_tensor = torch.tensor(audio_result)
                if len(audio_tensor.shape) == 1:
                    audio_tensor = audio_tensor.unsqueeze(0)

                buffer = io.BytesIO()
                torchaudio.save(buffer, audio_tensor, 24000, format='wav')
                wav_bytes = buffer.getvalue()

                del audio_result, audio_tensor, buffer
                if self.use_gpu and torch.cuda.is_available():
                    torch.cuda.empty_cache()

                logger.info(f"流式合成 {i+1}/{len(sentences)}: {sentence[:20]}")
                yield wav_bytes

            except Exception as e:
                logger.error(f"流式合成第{i+1}句失败: {e}")
                if self.use_gpu and torch.cuda.is_available():
                    torch.cuda.empty_cache()

    def clear_cache(self):
        """清空缓存"""
        self._cache.clear()
        logger.info("缓存已清空")
    
    def __del__(self):
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=False)
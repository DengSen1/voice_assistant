# Configuration settings
"""
本地语音助手配置文件
使用Coqui TTS，完全离线运行
"""
import pyaudio
from pathlib import Path

class Config:
    # 音频参数
    SAMPLE_RATE = 16000  # 16kHz采样率 (Whisper推荐)
    CHANNELS = 1         # 单声道
    CHUNK_SIZE = 1024    # 音频块大小
    FORMAT = pyaudio.paInt16  # 16位深
    
    # 录音参数
    SILENCE_THRESHOLD = 1200  # 静音阈值（根据环境调整）
    SILENCE_DURATION = 1.0   # 静音1秒后停止录音（从1.5秒优化至1秒）
    MAX_RECORD_DURATION = 10 # 最长录音时间（秒）
    
    # 语音识别模型
    WHISPER_MODEL_SIZE = "base"  # 可选: tiny, base, small, medium, large
    # tiny最快但准确率一般，medium较慢但准确率高
    
    # Coqui TTS配置
    # 使用实际下载的模型路径
    CACHE_DIR = Path.home() / ".local/share/tts"
    VOICE_SAMPLES_DIR = CACHE_DIR / "voice_samples"
    COQUI_MODEL_PATH = str(CACHE_DIR / "tts_models--multilingual--multi-dataset--xtts_v2")
    COQUI_USE_GPU = True  # 启用GPU加速
    COQUI_LANGUAGE = "zh-cn"
    COQUI_PRELOAD = True  # 启动时预加载模型
    
    # 声音样本配置 - 支持多用户
    DEFAULT_VOICE_SAMPLE = str(VOICE_SAMPLES_DIR / "default" / "voice.wav")
    USER1_VOICE_SAMPLE = str(VOICE_SAMPLES_DIR / "user1" / "voice.wav")
    USER2_VOICE_SAMPLE = str(VOICE_SAMPLES_DIR / "user2" / "voice.wav")
    REFERENCE_VOICE_SAMPLE = str(VOICE_SAMPLES_DIR / "reference" / "voice.wav")
    
    # 当前使用的声音样本（可动态切换）
    COQUI_VOICE_SAMPLE = DEFAULT_VOICE_SAMPLE
    
    # 问答引擎
    QA_DATA_FILE = "qa_data.json"
    HOTWORDS_FILE = "hotwords.json"

    # Ollama服务配置 - 本地部署
    OLLAMA_SERVER_IP = "127.0.0.1"     # 本地回环地址
    OLLAMA_SERVER_PORT = 11434          # Ollama默认端口
    OLLAMA_MODEL_NAME = "qwen3.5:0.8b" # 本地部署的模型
    OLLAMA_TIMEOUT = 10                # 请求超时时间（秒）
    OLLAMA_STREAM = True               # 是否流式返回
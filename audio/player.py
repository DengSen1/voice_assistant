# Audio player - 音频播放器模块文件头注释
"""
扬声器播放模块 - 提供音频文件播放功能
支持WAV文件播放和字节数据流式播放
优化版本：支持异步播放，避免阻塞主流程
"""
import pyaudio  # 导入PyAudio库，用于音频输入输出操作
import wave  # 导入wave模块，用于WAV文件读写操作
import os  # 导入操作系统接口模块，用于文件路径检查
import tempfile  # 导入临时文件模块，用于创建临时音频文件
import threading  # 导入线程模块，用于异步播放
import queue  # 导入队列模块，用于线程间通信
from loguru import logger  # 导入日志记录器，用于记录操作日志

class Player:  # 定义音频播放器类
    def __init__(self, config):  # 类的构造函数，初始化播放器实例
        self.config = config  # 保存配置对象，用于获取音频参数
        self.audio = pyaudio.PyAudio()  # 初始化PyAudio音频系统实例
        # 异步播放队列
        self.play_queue = queue.Queue()
        self.is_playing = False
        self.play_thread = None
        self._start_play_thread()
        
    def _start_play_thread(self):
        """启动播放线程"""
        def play_worker():
            while True:
                try:
                    audio_file = self.play_queue.get(timeout=1)
                    if audio_file is None:  # 退出信号
                        break
                    self._play_file_sync(audio_file)
                    self.play_queue.task_done()
                except queue.Empty:
                    continue
                except Exception as e:
                    logger.error(f"播放线程错误: {e}")
        
        self.play_thread = threading.Thread(target=play_worker, daemon=True)
        self.play_thread.start()
    
    def play_async(self, wav_file):
        """异步播放音频文件，不阻塞主流程"""
        if not os.path.exists(wav_file):
            logger.error(f"文件不存在: {wav_file}")
            return False
        
        self.play_queue.put(wav_file)
        logger.info(f"音频已加入播放队列: {wav_file}")
        return True
    
    def _play_file_sync(self, wav_file):
        """同步播放音频文件"""
        if not os.path.exists(wav_file):
            logger.error(f"文件不存在: {wav_file}")
            return False
        
        try:
            with wave.open(wav_file, 'rb') as wf:
                stream = self.audio.open(
                    format=self.audio.get_format_from_width(wf.getsampwidth()),
                    channels=wf.getnchannels(),
                    rate=wf.getframerate(),
                    output=True
                )
                
                data = wf.readframes(1024)
                while data:
                    stream.write(data)
                    data = wf.readframes(1024)
                
                stream.stop_stream()
                stream.close()

            if wav_file.startswith(tempfile.gettempdir()):
                os.unlink(wav_file)
            return True
                
        except Exception as e:
            logger.error(f"播放失败: {e}")
            return False
    
    def __del__(self):  # 定义析构函数，在对象销毁时自动调用
        # 停止播放线程
        if hasattr(self, 'play_queue'):
            self.play_queue.put(None)  # 发送退出信号
        if hasattr(self, 'play_thread') and self.play_thread:
            self.play_thread.join(timeout=1)
        
        if hasattr(self, 'audio'):  # 检查audio属性是否存在
            self.audio.terminate()  # 终止PyAudio音频系统，释放系统资源
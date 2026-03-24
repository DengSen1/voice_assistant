# Main entry point  # 程序入口注释
"""
主程序 - 本地语音助手
完全离线运行,无需网络和API密钥
优化版本：支持缓存、分段处理、异步播放
"""  # 模块文档字符串，描述程序功能
import os
import sys
import time
import tempfile
import argparse
import queue
from loguru import logger

# 导入配置  # 模块组织注释
from config import Config  # 导入配置类

# 导入音频模块  # 模块组织注释
from audio.recorder import Recorder  # 导入音频录制器类
from audio.player import Player  # 导入音频播放器类

# 导入核心处理模块  # 模块组织注释
from core.stt import LocalWhisperSTT  # 导入本地语音识别类
from core.tts import CoquiTTS  # 导入Coqui TTS语音合成类
from core.qa_engine import QAResponseEngine  # 导入问答引擎类

# 导入日志工具  # 模块组织注释
from utils.logger import setup_logger  # 导入日志配置函数

class VoiceAssistant:
    def __init__(self, use_clone=False):
        self.logger = setup_logger()
        self.logger.info("正在初始化语音助手...")
        self.config = Config()
        os.makedirs("logs", exist_ok=True)
        try:
            # 初始化各模块  # 注释块，说明以下操作

            # 使用低级文件描述符重定向stderr
            original_stderr_fd = sys.stderr.fileno()
            saved_stderr_fd = os.dup(original_stderr_fd)
            
            # 重定向stderr到/dev/null
            with open('/dev/null', 'w') as f:
                os.dup2(f.fileno(), original_stderr_fd)
                self.recorder = Recorder(self.config)
                self.player = Player(self.config)
                os.dup2(saved_stderr_fd, original_stderr_fd)# 恢复stderr
                os.close(saved_stderr_fd)
            
            self.stt = LocalWhisperSTT(self.config)
            self.tts = CoquiTTS(self.config, use_clone=use_clone)
            self.qa_engine = QAResponseEngine(self.config)  # 创建问答引擎对象，传入配置

            self.logger.info("语音助手初始化完成！")  # 输出初始化完成信息
        except Exception as e:  # 捕获所有异常
            self.logger.error(f"初始化失败: {e}")  # 输出错误日志
            sys.exit(1)  # 退出程序，返回状态码1表示异常退出

    def process_voice_input(self):  # 定义处理语音输入的方法
        """处理语音输入的核心流程"""  # 方法的文档字符串
        
        # 1. 录制语音
        audio_data = self.recorder.listen_for_speech()  # 调用录音器，监听并录制语音
                
        # 2. 语音识别
        user_text = self.stt.transcribe(audio_data)  # 调用语音识别，将音频转换为文本      

        self.logger.info(f"👤 用户: {user_text}")  # 输出用户识别的文本

        # 3. 获取回答
        answer = self.qa_engine.get_answer(user_text)  # 调用问答引擎，获取回答
        self.logger.info(f"🤖 助手: {answer}")  # 输出助手的回答

        # 4&5. 语音合成和播放回答
        self._handle_tts_and_play(answer)

        return user_text, answer  # 返回用户文本和助手回答
    
    def _handle_tts_and_play(self, text):
        """流式TTS合成并逐句播放"""
        for wav_chunk in self.tts.synthesize_streaming(text):
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                temp_file = tmp_file.name
                tmp_file.write(wav_chunk)
            self.player.play_async(temp_file)

    def run(self):  # 定义运行方法
        """主运行循环"""  # 方法的文档字符串
        self.logger.info("=" * 50)  # 输出分隔线
        self.logger.info("本地语音助手已启动（Coqui TTS版）")  # 输出启动信息
        self.logger.info("新特性：")  # 输出新功能标题
        self.logger.info("  - GPU加速：利用GTX 1660 Ti提升性能")  # 输出新功能1
        clone_status = "已启用" if self.tts.use_clone else "未启用（使用默认声音，速度更快）"
        self.logger.info(f"  - 声音克隆：{clone_status}")
        self.logger.info("  - 完全离线：无网络依赖，更快更稳定")  # 输出新功能3
        self.logger.info("提示：")  # 输出提示标题
        self.logger.info("  - 说话时自动开始录音")  # 输出使用提示1
        self.logger.info("  - 静音1.5秒后自动停止")  # 输出使用提示2
        self.logger.info("  - 按 Ctrl+C 退出")  # 输出使用提示3
        self.logger.info("=" * 50)  # 输出分隔线

        try:  # 开始异常捕获块
            while True:  # 无限循环，持续监听语音输入
                self.process_voice_input()  # 调用语音输入处理方法

        except KeyboardInterrupt:  # 捕获键盘中断信号（Ctrl+C）
            self.logger.info("\n收到退出信号，正在关闭...")  # 输出退出信息
        except Exception as e:  # 捕获其他异常
            self.logger.error(f"运行出错: {e}")  # 输出错误日志
        finally:  # 无论是否发生异常都会执行的代码块
            self.logger.info("语音助手已关闭")  # 输出关闭信息

def main():
    parser = argparse.ArgumentParser(description="本地语音助手")
    parser.add_argument("--clone", action="store_true", help="启用声音克隆（速度较慢）")
    args = parser.parse_args()
    assistant = VoiceAssistant(use_clone=args.clone)
    assistant.run()

if __name__ == "__main__":  # 判断是否作为主程序运行
    main()  # 调用主函数
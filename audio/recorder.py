# Audio recorder  # 模块功能注释
"""
麦克风录音模块 - 支持自动检测语音、静音停止
"""  # 模块文档字符串，描述模块功能
import pyaudio  # 导入PyAudio库，用于音频输入输出
import numpy as np  # 导入NumPy库，用于数值计算
import time  # 导入时间模块，用于计时
import wave  # 导入wave模块，用于音频文件处理
from loguru import logger  # 从loguru导入日志记录器


class Recorder:  # 定义录音器类
    def __init__(self, config):  # 初始化方法，接收配置参数
        self.config = config  # 保存配置对象到实例变量
        self.audio = pyaudio.PyAudio()  # 创建PyAudio实例，用于音频设备管理
        self.stream = None  # 初始化音频流为None，稍后动态创建

    def _calculate_volume(self, audio_data):  # 定义计算音量的私有方法
        """计算音频音量大小"""  # 方法的文档字符串
        # 将字节数据转换为numpy数组  # 注释块，说明以下操作
        audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32)  # 将字节数据转为16位整数数组，再转为32位浮点数
        # 计算RMS（均方根）作为音量指标  # 注释块，说明以下操作
        volume = np.sqrt(np.mean(audio_array**2))  # 计算音频数据的均方根值，作为音量指标
        return volume  # 返回计算得到的音量值

    def listen_for_speech(self):  # 定义监听语音的方法
        """
        监听并录制语音
        当检测到语音开始录音，当静音持续一定时间后停止
        """  # 方法的文档字符串，说明方法功能
        logger.info(f"正在监听语音... (阈值: {self.config.SILENCE_THRESHOLD})")  # 输出开始监听的日志信息

        # 打开音频流  # 注释块，说明以下操作
        self.stream = self.audio.open(  # 打开音频输入流
            format=self.config.FORMAT,  # 设置音频格式（如16位整数）
            channels=self.config.CHANNELS,  # 设置声道数（1=单声道，2=立体声）
            rate=self.config.SAMPLE_RATE,  # 设置采样率（如16000Hz）
            input=True,  # 设置为输入模式（录音）
            frames_per_buffer=self.config.CHUNK_SIZE  # 设置每次读取的音频帧数
        )

        frames = []  # 初始化音频帧列表，用于存储录制的音频数据
        is_recording = False  # 初始化录音状态标志，默认未录音
        silence_start = None  # 初始化静音开始时间，用于计时
        recording_start_time = None  # 记录实际开始录音的时间
        last_log_time = time.time()  # 记录上次输出日志的时间

        while True:  # 进入无限循环，持续监听音频
            # 读取音频数据  # 注释块，说明以下操作
            data = self.stream.read(self.config.CHUNK_SIZE, exception_on_overflow=False)  # 从音频流读取一帧音频数据，不因缓冲区溢出抛出异常
            volume = self._calculate_volume(data)  # 计算当前音频帧的音量


            # 检测是否超过静音阈值（正在说话）  # 注释块，说明以下操作
            if volume > self.config.SILENCE_THRESHOLD:  # 判断音量是否超过静音阈值
                if not is_recording:  # 如果当前未在录音状态
                    logger.info(f"检测到语音开始 (音量: {volume:.1f})")  # 输出检测到语音开始的日志
                    is_recording = True  # 将录音状态设为True，开始录音
                    recording_start_time = time.time()  # 记录实际开始录音的时间
                    frames = []  # 清空之前的静音数据帧

                frames.append(data)  # 将当前音频帧添加到录制帧列表
                silence_start = None  # 重置静音开始时间，表示有新语音输入

            elif is_recording:  # 如果当前正在录音但音量低于阈值（静音）
                # 录音中但现在是静音  # 注释块，说明以下操作
                frames.append(data)  # 保留静音帧，避免切断词语末尾

                if silence_start is None:  # 如果静音开始时间未记录
                    silence_start = time.time()  # 记录静音开始的当前时间
                elif time.time() - silence_start > self.config.SILENCE_DURATION:  # 如果静音持续时长超过配置值
                    # 静音持续时间足够长，停止录音  # 注释块，说明以下操作
                    logger.info(f"检测到语音结束，共录制 {len(frames)} 帧")  # 输出录音结束的日志
                    break  # 跳出循环，停止录音

            # 检查是否超过最大录音时间  # 注释块，说明以下操作
            if is_recording and recording_start_time and time.time() - recording_start_time > self.config.MAX_RECORD_DURATION:  # 判断录音时长是否超过最大限制
                logger.warning("达到最大录音时间，强制停止")  # 输出警告日志
                break  # 跳出循环，强制停止录音

        # 关闭流  # 注释块，说明以下操作
        self.stream.stop_stream()  # 停止音频流
        self.stream.close()  # 关闭音频流，释放资源

        if not frames:  # 如果没有录制到任何音频帧
            logger.info("未检测到语音")  # 输出未检测到语音的日志
            return None  # 返回None表示录音失败

        step1_time = time.time() - recording_start_time  # 记录第一步结束的时间
        logger.info(f"录音完成，耗时: {step1_time:.2f}秒")  # 输出录音完成的日志
        return b''.join(frames)  # 将所有音频帧拼接成字节数组并返回
        
    def save_audio(self, audio_data, filename="temp_audio.wav"):  # 定义保存音频的方法，接收音频数据和文件名参数
        """保存音频到文件"""  # 方法的文档字符串
        with wave.open(filename, 'wb') as wf:  # 以二进制写入模式打开WAV文件
            wf.setnchannels(self.config.CHANNELS)  # 设置音频声道数
            wf.setsampwidth(self.audio.get_sample_size(self.config.FORMAT))  # 设置音频采样宽度（字节数）
            wf.setframerate(self.config.SAMPLE_RATE)  # 设置音频采样率
            wf.writeframes(audio_data)  # 写入音频数据帧
        return filename  # 返回保存的文件名

    def __del__(self):  # 定义析构方法，对象销毁时自动调用
        """清理资源"""  # 方法的文档字符串
        if hasattr(self, 'audio'):  # 判断对象是否有audio属性
            self.audio.terminate()  # 终止PyAudio实例，释放音频设备资源
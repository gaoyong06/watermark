import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageDraw, ImageFont
import os
import threading
from queue import Queue
import math


class WatermarkApp:
    def __init__(self, root):
        self.root = root
        self.root.title("图片批量水印工具")
        self.root.geometry("900x700")

        # 变量
        self.selected_files = []
        self.watermark_path = None
        self.watermark_opacity = tk.DoubleVar(value=0.5)
        self.watermark_scale = tk.DoubleVar(value=0.2)
        self.position_var = tk.StringVar(value="右下")
        self.is_processing = False

        # 创建界面
        self.setup_ui()

    def setup_ui(self):
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 文件选择区域
        file_frame = ttk.LabelFrame(main_frame, text="1. 选择图片", padding="10")
        file_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        ttk.Button(file_frame, text="选择文件", command=self.select_files).grid(
            row=0, column=0, padx=5
        )
        ttk.Button(file_frame, text="选择文件夹", command=self.select_folder).grid(
            row=0, column=1, padx=5
        )
        ttk.Button(file_frame, text="清空列表", command=self.clear_files).grid(
            row=0, column=2, padx=5
        )

        # 文件列表
        self.file_listbox = tk.Listbox(file_frame, height=6, width=50)
        self.file_listbox.grid(
            row=1, column=0, columnspan=3, pady=5, sticky=(tk.W, tk.E)
        )

        scrollbar = ttk.Scrollbar(
            file_frame, orient=tk.VERTICAL, command=self.file_listbox.yview
        )
        scrollbar.grid(row=1, column=3, sticky=(tk.N, tk.S))
        self.file_listbox.config(yscrollcommand=scrollbar.set)

        # 水印选择区域
        watermark_frame = ttk.LabelFrame(main_frame, text="2. 选择水印", padding="10")
        watermark_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        ttk.Button(
            watermark_frame, text="选择水印图片", command=self.select_watermark
        ).grid(row=0, column=0, padx=5)
        self.watermark_label = ttk.Label(watermark_frame, text="未选择水印")
        self.watermark_label.grid(row=0, column=1, padx=5)

        # 水印设置
        settings_frame = ttk.LabelFrame(main_frame, text="3. 水印设置", padding="10")
        settings_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        # 透明度
        ttk.Label(settings_frame, text="透明度:").grid(row=0, column=0, sticky=tk.W)
        opacity_scale = ttk.Scale(
            settings_frame,
            from_=0,
            to=1,
            variable=self.watermark_opacity,
            orient=tk.HORIZONTAL,
            length=200,
            command=self.update_preview,
        )
        opacity_scale.grid(row=0, column=1, padx=5)
        self.opacity_value_label = ttk.Label(settings_frame, text="50%")
        self.opacity_value_label.grid(row=0, column=2)

        # 缩放
        ttk.Label(settings_frame, text="大小比例:").grid(row=1, column=0, sticky=tk.W)
        scale_scale = ttk.Scale(
            settings_frame,
            from_=0.05,
            to=0.5,
            variable=self.watermark_scale,
            orient=tk.HORIZONTAL,
            length=200,
            command=self.update_preview,
        )
        scale_scale.grid(row=1, column=1, padx=5)
        self.scale_value_label = ttk.Label(settings_frame, text="20%")
        self.scale_value_label.grid(row=1, column=2)

        # 位置选择
        ttk.Label(settings_frame, text="位置:").grid(row=2, column=0, sticky=tk.W)
        positions = ["左上", "右上", "左下", "右下"]
        position_combo = ttk.Combobox(
            settings_frame,
            textvariable=self.position_var,
            values=positions,
            state="readonly",
            width=10,
        )
        position_combo.grid(row=2, column=1, padx=5)
        position_combo.bind("<<ComboboxSelected>>", lambda e: self.update_preview())

        # 预览区域
        preview_frame = ttk.LabelFrame(main_frame, text="4. 预览", padding="10")
        preview_frame.grid(
            row=3, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5
        )

        self.preview_canvas = tk.Canvas(preview_frame, width=400, height=300, bg="gray")
        self.preview_canvas.pack()

        # 控制按钮
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=4, column=0, columnspan=2, pady=10)

        self.start_button = ttk.Button(
            control_frame, text="开始批量处理", command=self.start_processing
        )
        self.start_button.grid(row=0, column=0, padx=5)

        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            main_frame, variable=self.progress_var, maximum=100
        )
        self.progress_bar.grid(
            row=5, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5
        )

        self.status_label = ttk.Label(main_frame, text="就绪")
        self.status_label.grid(row=6, column=0, columnspan=2)

        # 配置网格权重
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(3, weight=1)
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # 绑定值变化事件
        self.watermark_opacity.trace_add("write", self.update_opacity_label)
        self.watermark_scale.trace_add("write", self.update_scale_label)

    def update_opacity_label(self, *args):
        self.opacity_value_label.config(
            text=f"{int(self.watermark_opacity.get() * 100)}%"
        )

    def update_scale_label(self, *args):
        self.scale_value_label.config(text=f"{int(self.watermark_scale.get() * 100)}%")

    def select_files(self):
        files = filedialog.askopenfilenames(
            title="选择图片文件",
            filetypes=[("图片文件", "*.jpg *.jpeg *.png *.bmp *.gif *.tiff")],
        )
        if files:
            for file in files:
                if file not in self.selected_files:
                    self.selected_files.append(file)
                    self.file_listbox.insert(tk.END, os.path.basename(file))

    def select_folder(self):
        folder = filedialog.askdirectory(title="选择图片文件夹")
        if folder:
            for file in os.listdir(folder):
                if file.lower().endswith(
                    (".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tiff")
                ):
                    full_path = os.path.join(folder, file)
                    if full_path not in self.selected_files:
                        self.selected_files.append(full_path)
                        self.file_listbox.insert(tk.END, file)

    def clear_files(self):
        self.selected_files.clear()
        self.file_listbox.delete(0, tk.END)

    def select_watermark(self):
        file = filedialog.askopenfilename(
            title="选择水印图片", filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp")]
        )
        if file:
            self.watermark_path = file
            self.watermark_label.config(text=os.path.basename(file))
            self.update_preview()

    def update_preview(self, *args):
        if not self.selected_files or not self.watermark_path:
            return

        try:
            # 加载第一张图片作为预览
            base_image = Image.open(self.selected_files[0]).convert("RGBA")

            # 调整预览大小
            base_image.thumbnail((400, 300), Image.Resampling.LANCZOS)

            # 加载水印
            watermark = Image.open(self.watermark_path).convert("RGBA")

            # 计算水印大小
            base_width, base_height = base_image.size
            watermark_width = int(base_width * self.watermark_scale.get())
            watermark_height = int(
                watermark.height * (watermark_width / watermark.width)
            )
            watermark = watermark.resize(
                (watermark_width, watermark_height), Image.Resampling.LANCZOS
            )

            # 调整透明度
            watermark = self.adjust_opacity(watermark, self.watermark_opacity.get())

            # 计算位置
            position = self.get_watermark_position(base_image.size, watermark.size)

            # 合成图片
            result = base_image.copy()
            result.paste(watermark, position, watermark)

            # 显示预览
            photo = ImageTk.PhotoImage(result)
            self.preview_canvas.create_image(200, 150, image=photo)
            self.preview_canvas.image = photo

        except Exception as e:
            print(f"预览错误: {e}")

    def adjust_opacity(self, image, opacity):
        if image.mode != "RGBA":
            image = image.convert("RGBA")

        # 创建新的alpha通道
        alpha = image.split()[-1]
        alpha = alpha.point(lambda p: int(p * opacity))
        image.putalpha(alpha)
        return image

    def get_watermark_position(self, base_size, watermark_size):
        base_width, base_height = base_size
        watermark_width, watermark_height = watermark_size

        margin = 10  # 边距

        if self.position_var.get() == "左上":
            return (margin, margin)
        elif self.position_var.get() == "右上":
            return (base_width - watermark_width - margin, margin)
        elif self.position_var.get() == "左下":
            return (margin, base_height - watermark_height - margin)
        else:  # 右下
            return (
                base_width - watermark_width - margin,
                base_height - watermark_height - margin,
            )

    def start_processing(self):
        if not self.selected_files:
            messagebox.showwarning("警告", "请先选择图片文件")
            return

        if not self.watermark_path:
            messagebox.showwarning("警告", "请先选择水印图片")
            return

        if self.is_processing:
            return

        # 选择输出文件夹
        output_folder = filedialog.askdirectory(title="选择输出文件夹")
        if not output_folder:
            return

        self.is_processing = True
        self.start_button.config(state="disabled")
        self.status_label.config(text="正在处理...")

        # 创建处理线程
        thread = threading.Thread(target=self.process_images, args=(output_folder,))
        thread.daemon = True
        thread.start()

    def process_images(self, output_folder):
        try:
            total_files = len(self.selected_files)

            for i, file_path in enumerate(self.selected_files):
                if not self.is_processing:
                    break

                try:
                    # 加载原图
                    base_image = Image.open(file_path).convert("RGBA")

                    # 加载水印
                    watermark = Image.open(self.watermark_path).convert("RGBA")

                    # 计算水印大小（相对于原图）
                    base_width, base_height = base_image.size
                    watermark_width = int(base_width * self.watermark_scale.get())
                    watermark_height = int(
                        watermark.height * (watermark_width / watermark.width)
                    )
                    watermark = watermark.resize(
                        (watermark_width, watermark_height), Image.Resampling.LANCZOS
                    )

                    # 调整透明度
                    watermark = self.adjust_opacity(
                        watermark, self.watermark_opacity.get()
                    )

                    # 计算位置
                    position = self.get_watermark_position(
                        base_image.size, watermark.size
                    )

                    # 合成图片
                    result = base_image.copy()
                    result.paste(watermark, position, watermark)

                    # 转换回RGB并保存
                    result = result.convert("RGB")

                    # 生成输出文件名
                    base_name = os.path.basename(file_path)
                    name, ext = os.path.splitext(base_name)
                    output_path = os.path.join(output_folder, f"{name}_水印{ext}")

                    # 保存图片
                    result.save(output_path, quality=95)

                    # 更新进度
                    progress = (i + 1) / total_files * 100
                    self.root.after(0, self.update_progress, progress)

                except Exception as e:
                    print(f"处理文件 {file_path} 时出错: {e}")

            self.root.after(0, self.processing_complete)

        except Exception as e:
            self.root.after(0, self.processing_error, str(e))

    def update_progress(self, value):
        self.progress_var.set(value)
        self.status_label.config(text=f"处理进度: {int(value)}%")

    def processing_complete(self):
        self.is_processing = False
        self.start_button.config(state="normal")
        self.status_label.config(text="处理完成！")
        messagebox.showinfo("完成", "图片批量水印添加完成！")

    def processing_error(self, error_msg):
        self.is_processing = False
        self.start_button.config(state="normal")
        self.status_label.config(text="处理失败")
        messagebox.showerror("错误", f"处理过程中出现错误:\n{error_msg}")


if __name__ == "__main__":
    root = tk.ThemedTk()
    root.get_themes()
    root.set_theme("radiance")  # 选择一个美观的主题

    app = WatermarkApp(root)
    root.mainloop()

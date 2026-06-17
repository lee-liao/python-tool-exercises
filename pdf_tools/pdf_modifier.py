from PyPDF2 import PdfWriter, PdfReader
import os

def merge_pdfs(input_paths, output_path):
    """合并多个PDF文件"""
    merger = PdfWriter()
    
    for path in input_paths:
        merger.append(path)
    
    with open(output_path, 'wb') as output_file:
        merger.write(output_file)

def split_pdf(input_path, output_dir):
    """将PDF拆分为单页文件"""
    reader = PdfReader(input_path)
    
    for page_num in range(len(reader.pages)):
        writer = PdfWriter()
        writer.add_page(reader.pages[page_num])
        
        output_path = os.path.join(output_dir, f'page_{page_num + 1}.pdf')
        with open(output_path, 'wb') as output_file:
            writer.write(output_file)

def rotate_pages(input_path, output_path, rotation):
    """旋转PDF页面"""
    reader = PdfReader(input_path)
    writer = PdfWriter()
    
    for page in reader.pages:
        page.rotate(rotation)
        writer.add_page(page)
    
    with open(output_path, 'wb') as output_file:
        writer.write(output_file)

def extract_pages(input_path, output_path, pages):
    """提取指定页面"""
    reader = PdfReader(input_path)
    writer = PdfWriter()
    
    for page_num in pages:
        if 0 <= page_num < len(reader.pages):
            writer.add_page(reader.pages[page_num])
    
    with open(output_path, 'wb') as output_file:
        writer.write(output_file)

if __name__ == "__main__":
    # 创建输入和输出目录
    current_dir = os.path.dirname(os.path.abspath(__file__))
    input_dir = os.path.join(current_dir, "input_pdfs")
    output_dir = os.path.join(current_dir, "output_pdfs")
    
    # 确保目录存在
    os.makedirs(input_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)
    
    # 合并PDF示例
    pdf_files = [
        os.path.join(input_dir, "file1.pdf"),
        os.path.join(input_dir, "file2.pdf")
    ]
    merge_pdfs(pdf_files, os.path.join(output_dir, "merged.pdf"))
    
    # 拆分PDF示例
    split_pdf(os.path.join(input_dir, "document.pdf"), output_dir)
    
    # 旋转页面示例（90度）
    rotate_pages(
        os.path.join(input_dir, "document.pdf"),
        os.path.join(output_dir, "rotated.pdf"),
        90
    )
    
    # 提取特定页面示例（提取第1、3、5页）
    extract_pages(
        os.path.join(input_dir, "document.pdf"),
        os.path.join(output_dir, "extracted.pdf"),
        [0, 2, 4]  # 页码从0开始
    )
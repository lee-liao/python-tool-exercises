import pdfplumber
import os

def analyze_pdf(pdf_path):
    try:
        with pdfplumber.open(pdf_path) as pdf:
            print(f"\n文件名: {os.path.basename(pdf_path)}")
            print(f"总页数: {len(pdf.pages)}")
            
            # 读取第一页作为示例
            first_page = pdf.pages[0]
            
            # 提取文本
            text = first_page.extract_text()
            print("\n第一页文本内容:")
            print("-" * 50)
            print(text[:500] + "..." if len(text) > 500 else text)
            
            # 提取表格（如果存在）
            tables = first_page.extract_tables()
            if tables:
                print("\n第一页表格内容:")
                print("-" * 50)
                for i, table in enumerate(tables, 1):
                    print(f"\n表格 {i}:")
                    for row in table:
                        print(row)
            
            # 获取页面尺寸
            print("\n页面信息:")
            print("-" * 50)
            print(f"宽度: {first_page.width}")
            print(f"高度: {first_page.height}")

    except Exception as e:
        print(f"处理PDF时出错: {str(e)}")

if __name__ == "__main__":
    # 替换为你的PDF文件路径
    pdf_path = "example.pdf"
    
    if os.path.exists(pdf_path):
        analyze_pdf(pdf_path)
    else:
        print(f"找不到文件: {pdf_path}")
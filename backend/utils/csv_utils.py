"""CSV 导入导出通用工具 — UTF-8 BOM 编码，Excel 友好"""
import csv
import io

from fastapi import UploadFile
from fastapi.responses import StreamingResponse


def export_csv(filename: str, data: list[dict], columns: list[str]) -> StreamingResponse:
    """将数据导出为 UTF-8 BOM CSV 文件，返回 StreamingResponse 触发浏览器下载。"""
    output = io.StringIO()
    output.write("\ufeff")  # UTF-8 BOM，确保 Excel 直接打开不乱码
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writeheader()
    for row in data:
        # 将 None 转为空字符串，datetime/date 对象直接字符串化
        safe_row = {}
        for col in columns:
            val = row.get(col, "")
            safe_row[col] = "" if val is None else str(val)
        writer.writerow(safe_row)
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


async def parse_csv(file: UploadFile) -> list[dict]:
    """解析上传的 CSV 文件，返回字典列表。自动处理 UTF-8 BOM。"""
    content = await file.read()
    text = content.decode("utf-8-sig")  # utf-8-sig 自动去除 BOM
    reader = csv.DictReader(io.StringIO(text))
    return [dict(row) for row in reader]

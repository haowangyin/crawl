from typing import Any


def success(data: Any = None, message: str = "success", code: int = 0) -> dict:
    return {"code": code, "message": message, "data": data}


def page_result(items: list[Any], page: int, page_size: int, total: int) -> dict:
    return success({"list": items, "page": page, "pageSize": page_size, "total": total})

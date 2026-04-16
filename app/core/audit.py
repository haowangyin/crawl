from sqlalchemy.orm import Session

from app.models.system import OperationLog
from app.models.user import User


def write_operation_log(
    db: Session,
    user: User | None,
    module: str,
    action: str,
    target_type: str,
    target_id: int | None = None,
    result_code: str = "0",
    result_message: str = "success",
    request_uri: str | None = None,
    request_method: str | None = None,
    request_ip: str | None = None,
    request_params_json: dict | None = None,
) -> None:
    log = OperationLog(
        user_id=user.id if user else None,
        module=module,
        action=action,
        target_type=target_type,
        target_id=target_id,
        request_uri=request_uri,
        request_method=request_method,
        request_ip=request_ip,
        request_params_json=request_params_json,
        result_code=result_code,
        result_message=result_message,
    )
    db.add(log)

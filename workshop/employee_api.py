"""応用Cの架空の社員情報API。Compose内からのみ利用する。"""

from fastapi import FastAPI, HTTPException

app = FastAPI(title="社員情報（研修用）")


@app.get("/employees/{employee_id}")
def employee(employee_id: str):
    if employee_id != "E001":
        raise HTTPException(status_code=404, detail="該当する社員がいません")
    return {
        "id": "E001",
        "name": "山田 太郎",
        "role": "一般社員",
        "department": "営業部",
        "department_head": "佐藤 花子",
    }

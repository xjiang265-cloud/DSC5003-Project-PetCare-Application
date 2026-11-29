# PetCare：Mac 启动说明

需要 Python 3.10 或更新版本。解压后，在终端进入项目目录（可输入 `cd `，再将项目文件夹拖入终端）：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python petcare_app.py
```

浏览器访问 http://127.0.0.1:5000/ 。终端按 Control-C 停止服务；下次启动先进入项目目录并执行 `source .venv/bin/activate` 和 `python petcare_app.py`。

数据库为 `database/clinic.db`，包含原始示例数据。运行时的更改会保存到该文件，请定期备份。也可以在启动前设置 `PETCARE_DB` 指向其他兼容的数据库文件。所有模块必须使用相同的数据库结构。病历的诊断和治疗选项来自已有病历；新增病历需要先有未取消且尚无病历的预约。兽医功能使用原附件中已有的整合版本；`veterinarian_original.py` 留作参考，无需单独运行。

已有病历的预约会保持完成状态，不能直接更换宠物或兽医。如需更正这些关联，先确认并删除对应病历，然后修改预约，再重新添加病历。

# 贡献说明

安装开发与测试依赖：

```bash
python -m pip install '.[weixin,test]'
```

测试必须离线运行，使用假凭据，不能读取维护者或 CI 的真实账号。行为改动应覆盖真正的边界：授权、持久事务、原生消息格式、大小限制或不确定发送恢复；不要只重复实现本身。

统一运行：

```bash
python -m pytest -q
python scripts/check_public_tree.py
python -m build
```

不要提交本机配置、Cookie、微信连接令牌、数据库、下载 URL、二维码、用户头像或验收聊天截图。讨论大文件问题时用生成的无私密内容样本。

提交说明描述问题触发条件、最终行为和验证范围。涉及上游代码改写时保留许可与来源声明。

普通问题可在 [Issues](https://github.com/zhangsanbase/muse_to_wechat/issues) 反馈，安全问题请按 SECURITY.md 私密报告。

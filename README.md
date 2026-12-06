# code-repair-agent

这是一个最小的 Python 代码修复 Agent。它读取 Git 的 `HEAD` 快照，让模型通过工具查看源码、修改允许编辑的文件、运行指定的单元测试，再用新快照重新验证交付的补丁。

## 第一道修复任务

订单达到免运费门槛时，运费应为 0 元。当前实现会对恰好达到门槛的订单收取 8 元。定位并修复计费逻辑，运行测试，再给出补丁和实际测试结果。

从仓库根目录运行以下命令。示例只使用 Python 标准库。

```powershell
python -m unittest discover -s examples/shipping_demo -v
```

初始提交中，低于门槛的测试通过，恰好达到门槛的测试以 `AssertionError: 8 != 0` 失败。修复后两条测试都应通过。每次评测可以从同一份初始提交开始，在单独的工作副本中运行。

## 运行 Agent

需要 Git、Python 3.10 或更新版本，以及支持 Chat Completions 工具调用的模型接口。在当前环境中设置 `REPAIR_API_KEY` 和 `REPAIR_MODEL`。如果使用其他兼容服务，将 `REPAIR_API_BASE` 指向该服务的 API 基础地址。

```powershell
python repair_agent.py --repo . --test-dir examples/shipping_demo --edit examples/shipping_demo/shipping.py --patch repair.patch "订单达到免运费门槛时，运费应该为 0。"
git apply --check repair.patch
```

源码以 `HEAD` 为准。模型能读取快照里的文本文件，修改范围由可重复传入的 `--edit` 指定。测试在临时副本中以当前用户权限运行，请使用你信任的仓库。模型接口会收到任务描述、模型读取的源码和工具结果。

当补丁在新快照中通过用例时，命令返回 0，测试失败时返回 1，运行出错时返回 2。测试输出和模型总结写到标准错误。省略 `--patch` 时，补丁写到标准输出。

## 验证 Agent 本身

以下测试使用模拟模型，检查生成的补丁能否通过 Git 检查，以及模型提前声称成功时，程序是否仍以实际测试结果为准。

```powershell
python -m unittest discover -s tests -v
```

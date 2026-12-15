# kai-mode 采用的共享规范（G3 试点）

> 每条 adopted / tailored / exception / not-applicable / pending。
> 高风险动作（写、付款、外发）强制人工确认；不可逆动作批准前禁止执行。

| 规范 | 状态 | 说明 |
|---|---|---|
| ui-tokens-001 令牌唯一源 | adopted | doctor board-tokens-sync |
| security-guardrail-001 护栏 | tailored | 沙箱/白名单/凭证隔离按本机落地，待验证证据 |
| security-scope-002 权限 | tailored | 透传与逐事实授权按调用点落地，待验证证据 |
| security-policy-003 策略 | tailored | 审批人=主人，可承诺边界见团队默认表 |
| security-enforce-004 执行点 | tailored | 调用前强制校验，待网关/钩子证据 |

## 项目档案与写权限人

档案见 `project-profile.json`：agent 清单（当前空）、写权限人 human:kaikaikid、写路径单线程。

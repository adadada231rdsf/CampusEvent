"""报名策略（Strategy 模式）。

对照实验指导书 关键任务 B：
- 定义抽象策略 RegistrationPolicy，把"一次报名申请应该落到什么状态"抽成接口；
- DirectPolicy / ApprovalPolicy 是两个实现；
- RegistrationService 只依赖接口，不写 if / elif 判类型；
- 后续新增"班级限定""抽签"等策略，只要加一个类并在 register_policy() 里注册即可，
  Service 一行都不用改。

v2（CR-01）：新增 GradeLimitedDirectPolicy —— "年级限定直接报名"。
设计选择说明：
- 报名状态仍然由 decide() 决定（年级限定活动提交即通过，属于直接报名的变体，所以继承 DirectPolicy）；
- 年级资格属于"某类活动额外的前置条件"，通过给策略基类的检查方法增加一个 student 参数、
  由子类覆盖 check() 实现，原有两个策略沿用基类默认行为，一行都没改；
- RegistrationService 只在调用 check() 时多传一个 student，核心流程（名额、开始时间、重复报名、事务）不变。
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from .constants import (
    ALL_POLICIES,
    GRADE_LIMITED_ALLOWED,
    POLICY_APPROVAL,
    POLICY_DIRECT,
    POLICY_GRADE_LIMITED,
    ST_APPROVED,
    ST_PENDING,
    SealError,
    grade_label,
)


class RegistrationPolicy(ABC):
    """报名策略接口。"""

    code: str = ""
    label: str = ""

    @abstractmethod
    def decide(self, seats_left: int) -> str:
        """返回这次申请最终落到哪个状态。seats_left 为当前剩余名额。"""

    @abstractmethod
    def requires_approval(self) -> bool:
        """是否需要管理员二次审核。"""

    # ---- 公共规则检查（所有策略共享，放在基类里，各实现不用重复写） ----
    # v2：增加 student 关键字参数（默认 None），原有调用方式保持兼容；
    # 只有需要校验学生属性的策略（如年级限定）才会用到它。
    def check(self, *, seats_left: int, capacity: int, student=None) -> None:
        if self.requires_approval():
            # 审核型报名只登记意向，不占名额；满员时连申请都不收
            if seats_left <= 0:
                raise SealError("活动名额已满，无法提交申请", "CAPACITY_FULL")
        else:
            if seats_left <= 0:
                raise SealError("活动名额已满，无法报名", "CAPACITY_FULL")


class DirectPolicy(RegistrationPolicy):
    """直接报名：提交即通过。"""

    code = POLICY_DIRECT
    label = "直接报名"

    def decide(self, seats_left: int) -> str:
        return ST_APPROVED

    def requires_approval(self) -> bool:
        return False


class ApprovalPolicy(RegistrationPolicy):
    """审核型：提交后进入待审核，待审核不占名额。"""

    code = POLICY_APPROVAL
    label = "需审核"

    def decide(self, seats_left: int) -> str:
        return ST_PENDING

    def requires_approval(self) -> bool:
        return True


class GradeLimitedDirectPolicy(DirectPolicy):
    """v2 / CR-01：年级限定直接报名。

    - 报名状态与直接报名一致（提交即"已通过"），所以继承 DirectPolicy；
    - 在公共规则（名额）之后，再校验学生年级必须在 {2, 3} 内；
    - 不符合时抛 GRADE_NOT_ALLOWED，由上层把提示展示给学生。
    """

    code = POLICY_GRADE_LIMITED
    label = "年级限定（大二/大三）"

    def check(self, *, seats_left: int, capacity: int, student=None) -> None:
        # 先走公共规则：名额、以及后续由 Service 统一做的开始时间/重复报名校验
        super().check(seats_left=seats_left, capacity=capacity)
        self.check_student(student)

    @staticmethod
    def check_student(student) -> None:
        if student is None:
            raise SealError("未获取到学生信息，无法校验年级", "STUDENT_REQUIRED")
        grade = int(student["grade"]) if "grade" in student.keys() else int(student.grade)
        if grade not in GRADE_LIMITED_ALLOWED:
            raise SealError(
                f"该活动仅限大二、大三学生报名，你当前是{grade_label(grade)}学生",
                "GRADE_NOT_ALLOWED",
            )


_POLICIES = {
    p.code: p for p in (DirectPolicy(), ApprovalPolicy(), GradeLimitedDirectPolicy())
}


def get_policy(code: Optional[str]) -> RegistrationPolicy:
    """按活动上的 policy_type 取策略实例（无状态，可共享）。"""
    try:
        return _POLICIES[code or ""]
    except KeyError:
        raise SealError(f"未知的报名策略：{code}", "UNKNOWN_POLICY")


def policy_labels() -> dict:
    return {code: get_policy(code).label for code in ALL_POLICIES}

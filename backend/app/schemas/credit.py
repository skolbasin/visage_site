from datetime import date
from decimal import Decimal
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

EarlyMode = Literal["reduce_term", "reduce_payment"]
MortgageKind = Literal["scheduled", "early", "adjustment"]
SavingsType = Literal["savings", "deposit"]
Capitalization = Literal["monthly", "at_maturity"]
SavingsEventKind = Literal[
    "topup",
    "withdraw",
    "transfer_out",
    "rate_change",
    "renew",
    "close",
]


class MortgagePaymentCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    occurred_on: date
    kind: MortgageKind
    amount: Decimal = Field(..., gt=0)
    early_mode: Optional[EarlyMode] = None
    comment: Optional[str] = Field(None, max_length=2000)

    @model_validator(mode="after")
    def _early_mode_required(self) -> "MortgagePaymentCreate":
        if self.kind == "early" and self.early_mode is None:
            raise ValueError("Для досрочного погашения выберите сокращение срока или платежа")
        if self.kind != "early":
            self.early_mode = None
        return self


class SavingsProductCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=120)
    product_type: SavingsType
    annual_rate: Decimal = Field(..., ge=0, le=100)
    capitalization: Capitalization = "monthly"
    opened_on: date
    term_months: Optional[int] = Field(None, ge=1, le=120)
    opening_amount: Decimal = Field(..., ge=0)
    comment: Optional[str] = Field(None, max_length=2000)

    @model_validator(mode="after")
    def _term_for_deposit(self) -> "SavingsProductCreate":
        if self.product_type == "deposit" and not self.term_months:
            raise ValueError("Для срочного вклада укажите срок в месяцах")
        if self.product_type == "savings":
            self.term_months = None
            self.capitalization = "monthly"
        if self.product_type == "deposit" and self.capitalization not in {
            "monthly",
            "at_maturity",
        }:
            raise ValueError("Некорректная капитализация")
        return self


class SavingsEventCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    occurred_on: date
    kind: SavingsEventKind
    amount: Decimal = Field(Decimal("0"), ge=0)
    annual_rate: Optional[Decimal] = Field(None, ge=0, le=100)
    counterparty_product_id: Optional[int] = None
    comment: Optional[str] = Field(None, max_length=2000)

    @model_validator(mode="after")
    def _kind_rules(self) -> "SavingsEventCreate":
        if self.kind in {"topup", "withdraw", "transfer_out"} and self.amount <= 0:
            raise ValueError("Сумма должна быть больше нуля")
        if self.kind == "transfer_out" and not self.counterparty_product_id:
            raise ValueError("Укажите продукт для перевода")
        if self.kind == "rate_change" and self.annual_rate is None:
            raise ValueError("Укажите новую ставку")
        return self


class MortgageCalculatorIn(BaseModel):
    principal: Decimal = Field(..., gt=0)
    annual_rate: Decimal = Field(..., ge=0, le=100)
    monthly_payment: Optional[Decimal] = Field(None, gt=0)
    months: Optional[int] = Field(None, ge=1, le=600)
    issued_on: date
    first_payment_on: date
    extra_amount: Optional[Decimal] = Field(None, ge=0)
    extra_mode: EarlyMode = "reduce_term"


class SavingsCalculatorIn(BaseModel):
    amount: Decimal = Field(..., ge=0)
    annual_rate: Decimal = Field(..., ge=0, le=100)
    months: int = Field(..., ge=1, le=600)
    capitalization: Capitalization = "monthly"
    monthly_topup: Decimal = Field(Decimal("0"), ge=0)

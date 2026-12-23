from app.db.base_class import Base

# Импортируем модели, чтобы Alembic их видел
from app.models.article import Article
from app.models.booking import Booking
from app.models.calendar_appointment import AppointmentGuest, CalendarAppointment
from app.models.client import Client, ClientEvent
from app.models.category import Category
from app.models.certificate import Certificate
from app.models.digest import DigestDispatch
from app.models.portfolio import PortfolioItem
from app.models.post import Post
from app.models.promo import PromoCode
from app.models.user import User
from app.models.question import Question
from app.models.expense import Expense, ExpenseCategory, ExpenseRecurring
from app.models.marketing import (
    MarketingQuarter,
    MarketingQuarterBlock,
    MarketingQuarterReview,
    MarketingQuarterTask,
    MarketingTop5Task,
    MarketingTop5Week,
)
from app.models.plan import PlanItem
from app.models.site_visit import SiteVisit
from app.models.traffic_source import MarketingTrafficMetric
from app.models.credit import (
    DepositRateSnapshot,
    MortgageEvent,
    MortgageLoan,
    MortgageScheduleItem,
    SavingsEvent,
    SavingsProduct,
)

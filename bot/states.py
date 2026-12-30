"""FSM states for customer order flow and admin actions."""

from aiogram.fsm.state import State, StatesGroup


class OrderStates(StatesGroup):
    selecting_service = State()
    selecting_package = State()
    entering_project_name = State()
    entering_ticker = State()
    entering_pump_url = State()
    entering_contact = State()
    entering_extra = State()
    reviewing_order = State()


class AdminStates(StatesGroup):
    # Package management
    adding_package = State()
    add_pkg_service = State()
    add_pkg_name = State()
    add_pkg_price = State()
    add_pkg_inclusions = State()
    add_pkg_duration = State()
    editing_package = State()
    edit_pkg_name = State()
    edit_pkg_price = State()
    edit_pkg_inclusions = State()
    edit_pkg_duration = State()
    edit_service_name = State()
    edit_service_description = State()

    # FAQ
    adding_faq_question = State()
    adding_faq_answer = State()
    editing_faq = State()
    editing_faq_question = State()
    editing_faq_answer = State()

    # Documents
    uploading_document = State()
    editing_document_title = State()

    # Broadcast
    composing_broadcast = State()
    confirming_broadcast = State()

    # Settings
    setting_wallet = State()
    setting_support = State()

    # Order management
    searching_order = State()
    searching_customer = State()
    updating_status = State()
    updating_payment = State()
    adding_order_note = State()

    # Announcements
    adding_announcement_title = State()
    adding_announcement_body = State()
    editing_announcement_title = State()
    editing_announcement_body = State()
    uploading_banner = State()

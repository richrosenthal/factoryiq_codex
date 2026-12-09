from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_app_launch_chat_filters_and_roi():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == "FactoryIQ"
    assert app.metric[0].value != "0"
    ask = next(button for button in app.button if button.label == "Ask selected question")
    ask.click().run()
    assert not app.exception
    assert len(app.chat_message) == 2
    assert "Reporting period" in app.chat_message[1].markdown[0].value
    next(widget for widget in app.multiselect if widget.label == "Manufacturing area").set_value(["04 · Alignment"]).run()
    assert not app.exception
    assert len(app.chat_message) == 0
    next(widget for widget in app.slider if widget.label == "Expected scrap reduction (%)").set_value(40).run()
    assert not app.exception


def test_app_line_filter_and_partial_date():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    # Exercise a dependent filter followed by a normal intermediate date state.
    next(widget for widget in app.multiselect if widget.label == "Production line").set_value(["L01"]).run()
    # Single-date input is a normal intermediate UI state, handled without exceptions.
    date = app.date_input[0].value[0]
    app.date_input[0].set_value((date,)).run()
    assert not app.exception
    assert any("end date" in info.value for info in app.info)

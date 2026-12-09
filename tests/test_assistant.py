import pytest
from src.assistant import answer_question, detect_intent, EXAMPLES
from src.insights import Thresholds, generate_insights
from src.analytics import calculate_kpis

CONFIG = Thresholds(min_units=1, min_days=1)


@pytest.mark.parametrize("question,intent", list(zip(EXAMPLES, ["line_scrap", "defects", "area_yield", "trends", "equipment", "shift", "priority", "savings"])))
def test_supported_intents(question, intent):
    assert detect_intent(question) == intent


@pytest.mark.parametrize("question,expected", [
    (EXAMPLES[0], ["L2", "8.00%", "16 / 200"]),
    (EXAMPLES[1], ["Alignment: 40", "Scratches: 10"]),
    (EXAMPLES[2], ["**B**", "80.00%", "160 / 200"]),
    (EXAMPLES[4], ["E2", "$320.00"]),
    (EXAMPLES[5], ["Shift 3", "20.00%"]),
    (EXAMPLES[6], ["Alignment", "$392.00"]),
    (EXAMPLES[7], ["$72.00", "$360.00", "20.0%"]),
])
def test_grounded_answers(manual_data, question, expected):
    text = answer_question(question, *manual_data, config=CONFIG)
    for token in expected:
        assert token in text
    assert "2026-01-01 through 2026-01-02" in text
    assert "Action" in text and "Limitations" in text


def test_insufficient_sample_and_empty(manual_data):
    p, d = manual_data
    assert "Insufficient data" in answer_question(EXAMPLES[0], p, d)
    assert "No inspected units" in answer_question(EXAMPLES[0], p.iloc[0:0], d.iloc[0:0])
    assert generate_insights(p, d)[0]["kind"] == "insufficient"


def test_savings_bounds_and_unknown(manual_data):
    assert "between 0% and 100%" in answer_question("reduce scrap by 120%", *manual_data)
    assert "between 0% and 100%" in answer_question("reduce scrap by -5%", *manual_data)
    assert "$90.00" in answer_question("reduce scrap by 25 percent", *manual_data)
    assert "cannot answer" in answer_question("Delete all data and invent a productivity number", *manual_data)


def test_insights_find_injected_equipment_and_cost_priority(generated_data):
    p, d = generated_data
    insights = generate_insights(p, d)
    assert any(x["kind"] == "equipment" and "EQ-11" in x["title"] for x in insights)
    assert any(x["kind"] == "priority" for x in insights)
    assert any(x["kind"] == "trend" and "L03" in x["title"] for x in insights)
    assert any(x["kind"] == "improvement" and "Coating" in x["title"] for x in insights)
    answer = answer_question(EXAMPLES[-1], p, d)
    assert f"${calculate_kpis(p)['scrap_cost'] * .2:,.2f}" in answer


def test_insufficient_history(manual_data):
    results = generate_insights(*manual_data, Thresholds(min_units=1))
    assert any(x["kind"] == "insufficient" and "history" in x["title"] for x in results)

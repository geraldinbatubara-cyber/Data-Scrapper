from app.normalizer import clean_number, normalize_dynamic_data, normalize_static_html


def test_clean_number_handles_bps_missing_and_decimal_values() -> None:
    assert clean_number("...") is None
    assert clean_number("12,5") == 12.5
    assert clean_number("1 250") == 1250


def test_normalize_static_html_expands_merged_cells() -> None:
    html = """
    <table>
      <tr><th rowspan="2">Wilayah</th><th colspan="2">Penduduk</th></tr>
      <tr><th>2024</th><th>2025</th></tr>
      <tr><td>Papua</td><td>100</td><td>110,5</td></tr>
    </table>
    """
    result = normalize_static_html(html)
    assert result["row_count"] == 1
    assert result["columns"] == ["Wilayah", "Penduduk - 2024", "Penduduk - 2025"]
    assert result["rows"][0]["Wilayah"] == "Papua"
    assert result["rows"][0]["Penduduk - 2025"] == 110.5


def test_normalize_dynamic_data_decodes_composite_keys() -> None:
    payload = {
        "var": [{"val": 145, "label": "Persentase rumah tangga", "unit": "Persen"}],
        "turvar": [{"val": 289, "label": "Listrik PLN"}],
        "vervar": [{"val": 9999, "label": "INDONESIA"}],
        "tahun": [{"val": 100, "label": "2000"}],
        "turtahun": [{"val": 0, "label": "Tahun"}],
        "datacontent": {"99991452891000": 83.68},
    }
    result = normalize_dynamic_data(payload)
    assert result["row_count"] == 1
    assert result["unmatched_count"] == 0
    assert result["rows"][0]["wilayah"] == "INDONESIA"
    assert result["rows"][0]["nilai"] == 83.68
    assert result["rows"][0]["satuan"] == "Persen"

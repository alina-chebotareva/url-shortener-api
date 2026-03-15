from app.services.security import generate_short_code


def test_generate_short_code_with_mock(mocker):
    mocker.patch("shortuuid.uuid", return_value="abcdef123456")

    code = generate_short_code()

    assert code == "abcdef"
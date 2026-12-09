from motionphoto2_gui.app import open_folder_command


def test_open_folder_command_linux():
    assert open_folder_command("/tmp/out", "Linux") == ["xdg-open", "/tmp/out"]


def test_open_folder_command_macos():
    assert open_folder_command("/tmp/out", "Darwin") == ["open", "/tmp/out"]


def test_open_folder_command_windows_uses_startfile():
    assert open_folder_command("C:\\out", "Windows") is None

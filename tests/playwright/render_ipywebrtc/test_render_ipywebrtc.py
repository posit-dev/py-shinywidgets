from __future__ import annotations

import re

import pytest
from playwright.sync_api import Browser, Page, expect
from tests.playwright.conftest import assert_no_unexpected_errors, collect_errors

PNG_HEADER = "89504e47"
WEBM_HEADER = "1a45dfa3"


@pytest.fixture(scope="module")
def webrtc_page(playwright) -> Page:  # type: ignore[no-untyped-def]
    # Camera/mic capture in headless Chromium needs the fake-media launch
    # flags (a fake camera/mic device and an auto-accepted permission prompt),
    # plus granted permissions on the context. The session-wide browser
    # fixture is shared with tests that don't pass these flags (whichever
    # test launches it first wins), so this test launches its own browser.
    browser: Browser = playwright.chromium.launch(
        headless=True,
        args=[
            "--use-fake-device-for-media-stream",
            "--use-fake-ui-for-media-stream",
        ],
    )
    context = browser.new_context(permissions=["camera", "microphone"])
    page = context.new_page()
    yield page
    browser.close()


def wait_for_camera(page: Page) -> None:
    page.wait_for_function(
        """() => {
            const v = document.querySelector('#cam video');
            return v && v.readyState >= 2 && v.videoWidth > 0;
        }""",
        timeout=30000,
    )


def test_camera_renders_and_fills_card(webrtc_page: Page, local_app) -> None:
    page = webrtc_page
    errors, failed_requests = collect_errors(page)
    page.goto(local_app.url)
    wait_for_camera(page)

    video = page.locator("#cam video")
    box = video.bounding_box()
    assert box is not None
    # The fake camera is 640x480 intrinsically; the 340px-high card leaves
    # ~290px of body, so the sizing CSS must have fit the video to the
    # container (letterboxed), not left it at its intrinsic 480 (overflowing
    # or underfilling)
    card = page.locator(".card").first.bounding_box()
    assert card is not None
    assert 200 < box["height"] < card["height"] - 40
    assert box["width"] > 0

    # An explicit output_widget(height=) fits the video to that height
    # (letterboxed), not leaves it at its intrinsic 480 clipped by the output
    fixed = page.locator("#cam_fixed video")
    page.wait_for_function(
        """() => {
            const v = document.querySelector('#cam_fixed video');
            return v && v.readyState >= 2 && v.videoWidth > 0;
        }""",
        timeout=30000,
    )
    fixed_box = fixed.bounding_box()
    assert fixed_box is not None
    assert 200 < fixed_box["height"] <= 250
    assert_no_unexpected_errors(errors, failed_requests)


def test_image_recorder_browser_and_python_driven(webrtc_page: Page, local_app) -> None:
    page = webrtc_page
    errors, failed_requests = collect_errors(page)
    page.goto(local_app.url)
    wait_for_camera(page)
    expect(page.locator("#snap_data")).to_have_text("none")

    # Browser-driven: the recorder's own snapshot button
    page.locator("#snap .widget-play button").first.click()
    expect(page.locator("#snap_data")).to_have_text(
        re.compile(rf"^\d+ bytes {PNG_HEADER}$"), timeout=15000
    )

    # Python-driven: an effect sets `.widget.recording = True`. Reload first
    # (a fresh session resets snap_data to "none") so matching bytes below
    # must come from this capture -- matching right after the browser-driven
    # snapshot above would pass vacuously
    page.goto(local_app.url)
    wait_for_camera(page)
    expect(page.locator("#snap_data")).to_have_text("none")
    page.click("#snap_py")
    expect(page.locator("#snap_data")).to_have_text(
        re.compile(rf"^\d+ bytes {PNG_HEADER}$"), timeout=15000
    )
    assert_no_unexpected_errors(errors, failed_requests)


def test_video_recorder_browser_driven(webrtc_page: Page, local_app) -> None:
    page = webrtc_page
    errors, failed_requests = collect_errors(page)
    page.goto(local_app.url)
    wait_for_camera(page)
    expect(page.locator("#vid_recording")).to_have_text("False")
    expect(page.locator("#vid_data")).to_have_text("none")

    record = page.locator("#vid .widget-play button").first
    record.click()
    page.wait_for_timeout(2000)
    record.click()
    # A 2s recording is tens of KB, never the ~110-byte header-only file a
    # same-flush start/stop produces
    expect(page.locator("#vid_data")).to_have_text(
        re.compile(rf"^\d+ bytes {WEBM_HEADER}$"), timeout=15000
    )
    size = int(page.locator("#vid_data").inner_text().split(" ")[0])
    assert size > 1000
    # Documented upstream limitation: the recorder's own button never syncs
    # the `recording` trait, so recording() is the signal for Python-driven
    # recording only (data() is the completion signal here)
    expect(page.locator("#vid_recording")).to_have_text("False")
    assert_no_unexpected_errors(errors, failed_requests)


def test_video_recorder_python_driven_separate_flushes(
    webrtc_page: Page, local_app
) -> None:
    page = webrtc_page
    errors, failed_requests = collect_errors(page)
    page.goto(local_app.url)
    wait_for_camera(page)

    # The documented start/stop pattern: one effect per flush
    page.click("#start_py")
    expect(page.locator("#vid_recording")).to_have_text("True", timeout=15000)
    page.wait_for_timeout(2000)
    page.click("#stop_py")
    expect(page.locator("#vid_recording")).to_have_text("False", timeout=15000)
    expect(page.locator("#vid_data")).to_have_text(
        re.compile(rf"^\d+ bytes {WEBM_HEADER}$"), timeout=15000
    )
    size = int(page.locator("#vid_data").inner_text().split(" ")[0])
    assert size > 1000
    assert_no_unexpected_errors(errors, failed_requests)

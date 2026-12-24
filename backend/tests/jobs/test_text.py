from unghosted.modules.jobs.text import html_to_text


def test_html_to_text():
    assert html_to_text("<li>Python &amp; Django</li><li>React<br>Next.js</li>") == "Python & Django\nReact\nNext.js"
    assert html_to_text("") == ""

"""Remove ChatGPT referral parameters from source URLs."""

import argparse
from urllib.parse import unquote_plus


def is_chatgpt_referral(field):
    name, separator, value = field.partition("=")
    return (
        separator == "="
        and unquote_plus(name).casefold() in {"source", "utm_source"}
        and unquote_plus(value).casefold() == "chatgpt.com"
    )


def clean_url(url):
    before_fragment, hash_sign, fragment = url.partition("#")
    address, question_mark, query = before_fragment.partition("?")
    if not question_mark or not address.lower().startswith(("https://", "http://")):
        return url

    # Keep query fields in their original order and encoding.
    fields = query.split("&")
    kept = [field for field in fields if not is_chatgpt_referral(field)]
    if kept == fields:
        return url
    suffix = "?" + "&".join(kept) if kept else ""
    return address + suffix + hash_sign + fragment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("urls", nargs="+", metavar="URL", help="Source URLs to clean")
    for url in parser.parse_args().urls:
        print(clean_url(url))


if __name__ == "__main__":
    main()

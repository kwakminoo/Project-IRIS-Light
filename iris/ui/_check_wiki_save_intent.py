"""Technical source parsing survives removal of natural-language wiki routing."""
from iris.knowledge.wiki_save_intent import extract_source_candidates


def main():
    assert extract_source_candidates("https://example.com/a") == ["https://example.com/a"]
    assert extract_source_candidates("위키에 저장했습니다") == []
    print("wiki sources ok")


if __name__ == "__main__":
    main()

"""Typed command shared by explicit Wiki tools and import workers."""
from dataclasses import dataclass


@dataclass(frozen=True)
class WikiCommand:
    op: str  # save | reprocess | open | delete | create | update | list
    source: str = ""
    rel_path: str = ""
    title: str = ""
    body: str = ""
    content: str = ""
    keep_original: bool = False
    summarize: bool = False
    translate: bool = False

    def needs_model(self) -> bool:
        if self.op == "reprocess":
            return True
        if self.op != "save":
            return False
        if self.keep_original and (self.summarize or self.translate):
            return True
        return self.summarize or self.translate

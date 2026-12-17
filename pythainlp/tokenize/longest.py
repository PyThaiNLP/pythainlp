# SPDX-FileCopyrightText: 2016-2026 PyThaiNLP Project
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0
"""
Tokenize Thai text into words with dictionary-based longest matching.

The implementation is based on code from Patorn Utenpattanun.

:See Also:
    * GitHub repository:
      https://github.com/patorn/thaitokenizer/blob/master/thaitokenizer/tokenizer.py
"""

from __future__ import annotations

import re
import threading
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from pythainlp.util import Trie

from pythainlp import thai_tonemarks
from pythainlp.tokenize import word_dict_trie

_FRONT_DEP_CHAR: list[str] = [
    "ะ",
    "ั",
    "า",
    "ำ",
    "ิ",
    "ี",
    "ึ",
    "ื",
    "ุ",
    "ู",
    "ๅ",
    "็",
    "์",
    "ํ",
]
_REAR_DEP_CHAR: list[str] = ["ั", "ื", "เ", "แ", "โ", "ใ", "ไ", "ํ"]
_TRAILING_CHAR: list[str] = ["ๆ", "ฯ"]

_RE_NONTHAI: re.Pattern[str] = re.compile(r"[A-Za-z\d]*")

_KNOWN: bool = True
_UNKNOWN: bool = False


def _include_trailing(text: str, begin_pos: int, word: str) -> str:
    """
    Append a trailing character (such as "ๆ") that follows a word.

    :param str text: whole text
    :param int begin_pos: position of the word in ``text``
    :param str word: word found at ``begin_pos``
    :return: the word, with the trailing character if one follows it
    :rtype: str
    """
    end_pos = begin_pos + len(word)
    if end_pos < len(text) and text[end_pos] in _TRAILING_CHAR:
        return text[begin_pos : end_pos + 1]
    return word


def _is_dependent_char(
    text: str, begin_pos: int, token_statuses: list[int]
) -> bool:
    """Check if an unknown character joins the previous token."""
    if begin_pos == 0 or text[begin_pos].isspace():
        return False
    return bool(
        text[begin_pos] in _FRONT_DEP_CHAR
        or text[begin_pos - 1] in _REAR_DEP_CHAR
        or text[begin_pos] in thai_tonemarks
        or (token_statuses and token_statuses[-1] == _UNKNOWN)
    )


def _group_spaces(tokens: list[str]) -> list[str]:
    """Group consecutive space tokens into one token."""
    grouped_tokens: list[str] = []
    for token in tokens:
        if token.isspace() and grouped_tokens and grouped_tokens[-1].isspace():
            grouped_tokens[-1] += token
        else:
            grouped_tokens.append(token)
    return grouped_tokens


class LongestMatchTokenizer:
    """Tokenize text into words with dictionary-based longest matching."""

    __trie: Trie

    def __init__(self, trie: Trie) -> None:
        """
        Initialize the tokenizer.

        :param pythainlp.util.Trie trie: dictionary trie
        """
        self.__trie: Trie = trie

    @staticmethod
    def __search_nonthai(text: str, pos: int = 0) -> Optional[str]:
        match = _RE_NONTHAI.match(text, pos)
        if not match:
            return None
        if match.group(0):
            return match.group(0)
        return None

    def __is_next_word_valid(self, text: str, begin_pos: int) -> bool:
        """
        Check if a known word or non-Thai text follows ``begin_pos``.

        Whitespace after ``begin_pos`` is skipped. The end of the text
        counts as valid.
        """
        len_text = len(text)
        pos = begin_pos
        while pos < len_text and text[pos].isspace():
            pos += 1

        if pos == len_text:
            return True

        if self.__search_nonthai(text, pos):
            return True

        # An empty string is a prefix of any text, so it counts too
        # if it is in the dictionary.
        return "" in self.__trie or bool(self.__trie.prefixes(text, pos))

    def __longest_matching(self, text: str, begin_pos: int) -> str:
        match = self.__search_nonthai(text, begin_pos)
        if match:
            return match

        word = None
        word_valid = None

        # Dictionary words that start at begin_pos, shortest first,
        # found in one walk down the trie.
        for w in self.__trie.prefixes(text, begin_pos):
            word = w
            if self.__is_next_word_valid(text, begin_pos + len(w)):
                word_valid = w

        if not word:
            return ""

        return _include_trailing(text, begin_pos, word_valid or word)

    def __segment(self, text: str) -> list[str]:
        begin_pos = 0
        len_text = len(text)
        tokens: list[str] = []
        token_statuses: list[int] = []
        while begin_pos < len_text:
            match = self.__longest_matching(text, begin_pos)
            if not match:
                if _is_dependent_char(text, begin_pos, token_statuses):
                    tokens[-1] += text[begin_pos]
                    token_statuses[-1] = _UNKNOWN
                else:
                    tokens.append(text[begin_pos])
                    token_statuses.append(_UNKNOWN)
                begin_pos += 1
            else:
                if begin_pos != 0 and text[begin_pos - 1] in _REAR_DEP_CHAR:
                    tokens[-1] += match
                else:
                    tokens.append(match)
                    token_statuses.append(_KNOWN)
                begin_pos += len(match)

        return _group_spaces(tokens)

    def tokenize(self, text: str) -> list[str]:
        """
        Tokenize text into words.

        :param str text: text to be tokenized
        :return: list of words
        :rtype: list[str]
        """
        tokens = self.__segment(text)
        return tokens


_tokenizers: dict[int, LongestMatchTokenizer] = {}
_tokenizers_lock: threading.Lock = threading.Lock()


def segment(text: str, custom_dict: Optional[Trie] = None) -> list[str]:
    """
    Tokenize text into words with dictionary-based longest matching.

    This function is thread-safe. It uses a lock to protect access to the
    internal tokenizer cache.

    :param str text: text to be tokenized
    :param pythainlp.util.Trie custom_dict: dictionary trie
        (default: the default word trie)
    :return: list of words
    :rtype: list[str]
    """
    if not text or not isinstance(text, str):
        return []

    if not custom_dict:
        custom_dict = word_dict_trie()

    custom_dict_ref_id = id(custom_dict)

    # Thread-safe access to the tokenizers cache
    with _tokenizers_lock:
        if custom_dict_ref_id not in _tokenizers:
            _tokenizers[custom_dict_ref_id] = LongestMatchTokenizer(
                custom_dict
            )
        tokenizer = _tokenizers[custom_dict_ref_id]

    return tokenizer.tokenize(text)

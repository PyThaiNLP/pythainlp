# SPDX-FileCopyrightText: 2016-2026 PyThaiNLP Project
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0
"""
Spell checker using Peter Norvig's algorithm.

The spelling dictionary can be customized.
The default spelling dictionary is based on Phupha: Thai Word Frequency
Dataset, filtered with the Royal Society of Thailand word list.

Based on Peter Norvig's Python code from https://norvig.com/spell-correct.html
"""

from __future__ import annotations

from collections import Counter
from string import digits
from typing import TYPE_CHECKING, Optional, Union, cast

if TYPE_CHECKING:
    from collections.abc import Callable, ItemsView, Iterable, Iterator

from pythainlp import thai_digits, thai_letters
from pythainlp.corpus import phupha, thai_orst_words
from pythainlp.util import is_thai_char

_THAI_LETTERS: frozenset[str] = frozenset(thai_letters)


def _no_filter(word: str) -> bool:
    return True


def _is_thai_and_not_num(word: str) -> bool:
    for ch in word:
        if ch != "." and not is_thai_char(ch):
            return False
        if ch in thai_digits or ch in digits:
            return False
    return True


def _keep(
    word_freq: tuple[str, int],
    min_freq: int,
    min_len: int,
    max_len: int,
    dict_filter: Optional[Callable[[str], bool]],
) -> bool:
    """
    Check if a word has the required minimum frequency and length.

    The word must have a frequency of at least ``min_freq`` and a length
    between ``min_len`` and ``max_len`` (inclusive).

    :param tuple[str, int] word_freq: word and its frequency
    :param int min_freq: minimum frequency of a word to keep
    :param int min_len: minimum length (in characters) of a word to keep
    :param int max_len: maximum length (in characters) of a word to keep
    :param Optional[Callable[[str], bool]] dict_filter: function that
        returns ``True`` for a word to keep
    :return: ``True`` if the word satisfies all conditions
    :rtype: bool
    """
    if not word_freq or word_freq[1] < min_freq:
        return False

    word = word_freq[0]
    if not (word and min_len <= len(word) <= max_len and word[0] != "."):
        return False

    if not dict_filter:
        dict_filter = _no_filter

    return dict_filter(word)


def _next_letters(words: Iterable[str]) -> dict[str, str]:
    """
    Map every prefix of the words to the Thai letters that can follow it.

    An edit can only add a Thai letter, so other characters are left out.

    :param Iterable[str] words: words to index
    :return: prefixes, each with the Thai letters that follow it
    :rtype: dict[str, str]
    """
    prefixes = {word[:i] for word in words for i in range(len(word) + 1)}
    following = dict.fromkeys(prefixes, "")
    for prefix in prefixes:
        if prefix and prefix[-1] in _THAI_LETTERS:
            following[prefix[:-1]] += prefix[-1]
    return following


def _edits_at_start(text: str, letters: str) -> list[tuple[list[str], str]]:
    """
    List the single edits at the start of a text.

    :param str text: text to edit
    :param str letters: letters that an edit can add
    :return: pairs of the possible new beginnings and the rest of the text
    :rtype: list[tuple[list[str], str]]
    """
    edits = [(list(letters), text)]  # insert
    if text:
        edits.append((["", *letters], text[1:]))  # delete or replace
    if len(text) > 1:
        edits.append(([text[1] + text[0]], text[2:]))  # transpose
    return edits


def _edit_once(
    head: str,
    tail: str,
    following: dict[str, str],
    endings: Optional[set[str]] = None,
) -> Iterator[tuple[str, str]]:
    """
    Make one edit in the tail, wherever a dictionary word can still match.

    An edit deletes, replaces, or inserts a character, or transposes two
    adjacent characters.

    :param str head: part of the word that is final
    :param str tail: part of the word that can be edited
    :param dict[str, str] following: prefixes from :func:`_next_letters`
    :param Optional[set[str]] endings: endings of the dictionary words, to
        skip a new tail that is not one of them. Use it for the last edit
    :return: new (head, tail) pairs, split after the edit
    :rtype: Iterator[tuple[str, str]]
    """
    for i in range(len(tail) + 1):
        left = head + tail[:i]
        letters = following.get(left)
        if letters is None:  # no dictionary word starts like this
            return
        for beginnings, rest in _edits_at_start(tail[i:], letters):
            if endings is None or rest in endings:
                for beginning in beginnings:
                    yield left + beginning, rest


def _edit_transposed(
    word: str, following: dict[str, str]
) -> Iterator[tuple[str, str]]:
    """
    Make the double edits that change a pair of characters twice.

    These start or end with a transposition and cannot be made as two
    separate edits from left to right: "ab" to "b?a", "abc" to "ca",
    "bca", or "cab".

    :param str word: input word
    :param dict[str, str] following: prefixes from :func:`_next_letters`
    :return: (head, tail) pairs, split after the edits
    :rtype: Iterator[tuple[str, str]]
    """
    for i in range(len(word) - 1):
        left, first, second = word[:i], word[i], word[i + 1]
        if left not in following:
            return
        for letter in following.get(left + second, ""):
            yield left + second + letter + first, word[i + 2 :]
        if i + 2 < len(word):
            third, right = word[i + 2], word[i + 3 :]
            yield left + third + first, right
            yield left + second + third + first, right
            yield left + third + first + second, right


def _convert_custom_dict(
    custom_dict: Union[
        dict[str, int], Iterable[str], Iterable[tuple[str, int]]
    ],
    min_freq: int,
    min_len: int,
    max_len: int,
    dict_filter: Optional[Callable[[str], bool]],
) -> list[tuple[str, int]]:
    """
    Convert a custom dictionary to a list of (word, frequency) tuples.

    :param custom_dict: custom spelling dictionary
    :type custom_dict: Union[dict[str, int], Iterable[str],
        Iterable[tuple[str, int]]]
    :param int min_freq: minimum frequency of a word to keep
    :param int min_len: minimum length (in characters) of a word to keep
    :param int max_len: maximum length (in characters) of a word to keep
    :param Optional[Callable[[str], bool]] dict_filter: function that
        returns ``True`` for a word to keep
    :return: list of (word, frequency) tuples
    :rtype: list[tuple[str, int]]
    :raises TypeError: if the dictionary members are neither words nor
        (word, frequency) tuples
    """
    if isinstance(custom_dict, dict):
        custom_dict = list(custom_dict.items())

    i = iter(custom_dict)
    first_member = next(i)

    result: list[tuple[str, int]]

    if isinstance(first_member, str):
        # create tuples of a word with frequency equaling 1,
        # and filter word list
        custom_dict = cast("Iterable[str]", custom_dict)
        result = [
            (word, 1)
            for word in custom_dict
            if _keep((word, 1), 1, min_len, max_len, dict_filter)
        ]
    elif isinstance(first_member, tuple):
        # filter word list
        custom_dict = cast("Iterable[tuple[str, int]]", custom_dict)
        result = [
            word_freq
            for word_freq in custom_dict
            if _keep(word_freq, min_freq, min_len, max_len, dict_filter)
        ]
    else:
        raise TypeError(
            "custom_dict must be either Dict[str, int], "
            "Iterable[Tuple[str, int]], or Iterable[str]"
        )

    return result


class NorvigSpellChecker:
    """Check and correct spelling using Peter Norvig's algorithm."""

    def __init__(
        self,
        custom_dict: Optional[
            Union[dict[str, int], Iterable[str], Iterable[tuple[str, int]]]
        ] = None,
        min_freq: int = 2,
        min_len: int = 2,
        max_len: int = 40,
        dict_filter: Optional[Callable[[str], bool]] = _is_thai_and_not_num,
    ) -> None:
        """
        Initialize Peter Norvig's spell checker.

        The spelling dictionary can be customized. By default, it is from
        `Phupha: Thai Word Frequency Dataset
        <https://github.com/PyThaiNLP/Phupha-Word-freq>`_
        (filtered with the Royal Society of Thailand word list).

        Norvig's spell checker chooses the most likely corrected spelling
        of a word by searching for candidate words based on edit distance.
        Then, it selects the candidate with the highest word occurrence
        probability.

        :param custom_dict: custom spelling dictionary, one of:

            (1) a dict with words (``str``) as keys and frequencies
                (``int``) as values;
            (2) an iterable (list, tuple, or set) of tuples of word and
                frequency: ``(str, int)``; or
            (3) an iterable of words (``str``) without frequencies;
                in this case, ``1`` is assigned to every word.

            The default is the Phupha dataset, filtered with the Royal
            Society of Thailand word list (38,160 words).
        :type custom_dict: Union[dict[str, int], Iterable[str],
            Iterable[tuple[str, int]]], optional
        :param int min_freq: minimum frequency of a word to keep
            (default: 2)
        :param int min_len: minimum length (in characters) of a word to
            keep (default: 2)
        :param int max_len: maximum length (in characters) of a word to
            keep (default: 40)
        :param Optional[Callable[[str], bool]] dict_filter: function to
            filter the dictionary. The default filter removes any word
            with numbers or non-Thai characters. Use ``None`` for no filter
        """
        if not custom_dict:  # default, use Phupha filtered with ORST words
            orst_words = thai_orst_words()
            custom_dict = [
                (word, freq)
                for word, freq in phupha.word_freqs()
                if word in orst_words
            ]

        if not dict_filter:
            dict_filter = _no_filter

        custom_dict = _convert_custom_dict(
            custom_dict, min_freq, min_len, max_len, dict_filter
        )

        self.__WORDS: Counter[str] = Counter(dict(custom_dict))
        self.__WORDS += Counter()  # remove zero and negative counts
        self.__WORDS_TOTAL: int = sum(self.__WORDS.values())
        # (_next_letters(), endings) of the words, built on first use
        self.__index: Optional[tuple[dict[str, str], set[str]]] = None

    def dictionary(self) -> ItemsView[str, int]:
        """
        Return the spelling dictionary used by this spell checker.

        :return: spelling dictionary of this instance
        :rtype: ItemsView[str, int]

        :Example:

            >>> from pythainlp.spell import (
            ...     NorvigSpellChecker,
            ... )  # doctest: +SKIP

            >>> dictionary = [
            ...     ("หวาน", 30),
            ...     ("มะนาว", 2),
            ...     ("แอบ", 3223),
            ... ]  # doctest: +SKIP

            >>> checker = NorvigSpellChecker(
            ...     custom_dict=dictionary
            ... )  # doctest: +SKIP
            >>> checker.dictionary()  # doctest: +SKIP
            dict_items([('หวาน', 30), ('มะนาว', 2), ('แอบ', 3223)])
        """
        return self.__WORDS.items()

    def known(self, words: Iterable[str]) -> list[str]:
        """
        Return the given words that are found in the spelling dictionary.

        :param Iterable[str] words: words to look up in the spelling
            dictionary
        :return: intersection of the given words and words in the
            spelling dictionary
        :rtype: list[str]

        :Example:

            >>> from pythainlp.spell import (
            ...     NorvigSpellChecker,
            ... )  # doctest: +SKIP

            >>> checker = NorvigSpellChecker()  # doctest: +SKIP

            >>> checker.known(["เพยน", "เพล", "เพลง"])  # doctest: +SKIP
            ['เพล', 'เพลง']

            >>> checker.known(["ยกไ", "ไฟล์ม"])  # doctest: +SKIP
            []

            >>> checker.known([])  # doctest: +SKIP
            []
        """
        return [w for w in words if w in self.__WORDS]

    def prob(self, word: str) -> float:
        """
        Return the occurrence probability of a word.

        The probability is according to the spelling dictionary.

        :param str word: word to get the occurrence probability of
        :return: word occurrence probability
        :rtype: float

        :Example:

            >>> from pythainlp.spell import (
            ...     NorvigSpellChecker,
            ... )  # doctest: +SKIP

            >>> checker = NorvigSpellChecker()  # doctest: +SKIP

            >>> checker.prob("ครัช")  # doctest: +SKIP
            0.0

            >>> checker.prob("รัก")  # doctest: +SKIP
            0.0006959172792052158

            >>> checker.prob("น่ารัก")  # doctest: +SKIP
            9.482306849763902e-05
        """
        return self.__WORDS[word] / self.__WORDS_TOTAL

    def freq(self, word: str) -> int:
        """
        Return the frequency of a word.

        The frequency is according to the spelling dictionary.

        :param str word: word to get the frequency of
        :return: frequency of the word in the spelling dictionary
        :rtype: int

        :Example:

            >>> from pythainlp.spell import (
            ...     NorvigSpellChecker,
            ... )  # doctest: +SKIP

            >>> checker = NorvigSpellChecker()  # doctest: +SKIP

            >>> checker.freq("ปัญญา")  # doctest: +SKIP
            3639

            >>> checker.freq("บิญชา")  # doctest: +SKIP
            0
        """
        return self.__WORDS[word]

    def _known_edits(self, word: str) -> list[str]:
        """
        Return the dictionary words closest to a word, within two edits.

        :param str word: input word
        :return: dictionary words with an edit distance of 1; if there are
            none, those with an edit distance of 2
        :rtype: list[str]
        """
        if self.__index is None:
            words = self.__WORDS
            endings = {w[i:] for w in words for i in range(len(w) + 1)}
            self.__index = (_next_letters(words), endings)
        following, endings = self.__index

        once = _edit_once("", word, following, endings)
        candidates = self.known({head + tail for head, tail in once})
        if candidates:
            return candidates

        twice = {
            left + right
            for head, tail in set(_edit_once("", word, following))
            for left, right in _edit_once(head, tail, following, endings)
        }
        twice.update(
            head + tail for head, tail in _edit_transposed(word, following)
        )
        return self.known(twice)

    def spell(self, word: str) -> list[str]:
        """
        Return correctly spelled words that are similar to a word.

        The similarity is by edit distance. The returned words are sorted
        by word frequency in the spelling dictionary, in descending order.
        Words with the same frequency are sorted by code point.

        First, if the word is spelled correctly, this method returns a
        list of exactly one word, which is the word itself.
        Next, this method looks for all correctly spelled words with an
        edit distance of 1 from the word.
        If there is no such word, the search expands to words with an
        edit distance of 2.
        If that still fails, this method returns a list of the input word.

        :param str word: word to be checked
        :return: list of possible correct words within 1 or 2 edit distance,
            sorted by frequency of occurrence in the spelling dictionary
            in descending order
        :rtype: list[str]

        :Example:

            >>> from pythainlp.spell import (
            ...     NorvigSpellChecker,
            ... )  # doctest: +SKIP

            >>> checker = NorvigSpellChecker()  # doctest: +SKIP

            >>> checker.spell("เส้นตรบ")  # doctest: +SKIP
            ['เส้นตรง']

            >>> checker.spell("ครัช")  # doctest: +SKIP
            ['ครับ', 'ครัว', 'รัช', 'ครัม', 'ครัน',
            'วรัช', 'ครัส', 'ปรัช', 'บรัช', 'ครัง',
            'คัช', 'คลัช', 'ครัย', 'ครัด']
        """
        if not word:
            return [""]

        candidates = self.known([word]) or self._known_edits(word) or [word]

        return sorted(candidates, key=lambda w: (-self.freq(w), w))

    def correct(self, word: str) -> str:
        """
        Return the most probable correct spelling of a word.

        The probability is from the spelling dictionary.

        :param str word: word to be corrected
        :return: corrected word
        :rtype: str

        :Example:

            >>> from pythainlp.spell import (
            ...     NorvigSpellChecker,
            ... )  # doctest: +SKIP

            >>> checker = NorvigSpellChecker()  # doctest: +SKIP

            >>> checker.correct("ปัญชา")  # doctest: +SKIP
            'ปัญหา'

            >>> checker.correct("บิญชา")  # doctest: +SKIP
            'บัญชา'

            >>> checker.correct("มิตรภาบ")  # doctest: +SKIP
            'มิตรภาพ'
        """
        if not word:
            return ""

        # Check for numeric type
        try:
            if "." in word:
                float(word)
            else:
                int(word)
            return word
        except ValueError:
            pass

        return self.spell(word)[0]

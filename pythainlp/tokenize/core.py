# SPDX-FileCopyrightText: 2016-2026 PyThaiNLP Project
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0
"""Tokenize text into words, sentences, paragraphs, and subwords."""

from __future__ import annotations

import re
from collections import deque
from collections.abc import Callable  # noqa: TC003  # for get_type_hints()
from typing import TYPE_CHECKING, Optional, Union, cast

if TYPE_CHECKING:
    from collections.abc import Iterable

from pythainlp.tokenize import (
    DEFAULT_SENT_TOKENIZE_ENGINE,
    DEFAULT_SUBWORD_TOKENIZE_ENGINE,
    DEFAULT_SYLLABLE_TOKENIZE_ENGINE,
    DEFAULT_WORD_TOKENIZE_ENGINE,
    word_dict_trie,
)
from pythainlp.tokenize._registry import (
    SUBWORD_ENGINES,
    SYLLABLE_ENGINES,
    WORD_ENGINES,
    WORD_ENGINES_WITHOUT_CUSTOM_DICT,
    EngineTable,
    engine_not_found,
    find_engine,
    get_engine,
    segment_sentences,
    wtp_size,
)
from pythainlp.tokenize._utils import (
    apply_postprocessors,
    rejoin_formatted_num,
    strip_whitespace,
)
from pythainlp.util.trie import Trie, dict_trie

_RE_WHITESPACE: re.Pattern[str] = re.compile(r"\s")
_RE_WORD_CHAR: re.Pattern[str] = re.compile(r"\w")


def word_detokenize(
    segments: Union[list[list[str]], list[str]], output: str = "str"
) -> Union[list[list[str]], str]:
    """
    Detokenize lists of words into text.

    Join the words in each sentence into text.

    :param segments: list of words, or list of sentences each
        with a list of words
    :type segments: Union[list[list[str]], list[str]]
    :param str output: output type, ``"str"`` or ``"list"``
    :return: Thai text
    :rtype: Union[list[list[str]], str]

    :Example:

        >>> from pythainlp.tokenize import word_detokenize
        >>> word_detokenize(["เรา", "เล่น"])
        'เราเล่น'
    """
    if not segments:
        return "" if output == "str" else []

    if isinstance(segments[0], str):
        segments = [segments]

    from pythainlp import thai_characters

    list_all: list[list[str]] = [
        _detokenize_words(words, thai_characters) for words in segments
    ]

    if output == "list":
        return list_all

    return " ".join("".join(sent_tokens) for sent_tokens in list_all)


# Role of a word in word_detokenize, used by the next word.
_PLAIN = 0
_SPACE = 1  # whitespace word that follows a non-whitespace word
_MARK = 2  # Thai iteration mark "ๆ"


def _detokenize_words(words: list[str], thai_characters: str) -> list[str]:
    """
    Insert spaces between the words of one sentence.

    :param list[str] words: list of words in one sentence
    :param str thai_characters: characters that count as Thai
    :return: list of words with spaces inserted
    :rtype: list[str]
    """
    tokens: list[str] = []
    prev_role = _PLAIN
    for j, w in enumerate(words):
        if not w:
            prev_role = _PLAIN
            continue
        role = _PLAIN
        if j > 0:
            add_space, role = _space_before(
                w, words[j - 1], prev_role, thai_characters
            )
            if add_space:
                tokens.append(" ")
        tokens.append(w)
        prev_role = role
    return tokens


def _space_before(
    w: str, p_w: str, prev_role: int, thai_characters: str
) -> tuple[bool, int]:
    """
    Decide whether a space goes before a word, and find its role.

    :param str w: word
    :param str p_w: previous word
    :param int prev_role: role of the previous word
    :param str thai_characters: characters that count as Thai
    :return: whether to add a space, and the role of the word
    :rtype: tuple[bool, int]
    """
    # w is a number or another language, and neither word is whitespace
    if w[0] not in thai_characters and not w.isspace() and not p_w.isspace():
        return True, _PLAIN
    # p_w is a number or another language and is not whitespace
    if p_w and p_w[0] not in thai_characters and not p_w.isspace():
        return True, _PLAIN
    if w == "ๆ":
        return not p_w.isspace(), _MARK
    if w.isspace() and prev_role != _SPACE:
        return False, _SPACE
    return prev_role == _MARK, _PLAIN


def word_tokenize(
    text: str,
    custom_dict: Optional[Trie] = None,
    engine: str = DEFAULT_WORD_TOKENIZE_ENGINE,
    keep_whitespace: bool = True,
    join_broken_num: bool = True,
) -> list[str]:
    """
    Tokenize text into words.

    :param str text: text to be tokenized
    :param str engine: name of the word tokenizer engine.
        Options:

        * *attacut* - wrapper for
          `AttaCut <https://github.com/PyThaiNLP/attacut>`_,
          learning-based approach
        * *budoux* - wrapper for
          `budoux <https://github.com/google/budoux>`_
        * *deepcut* - wrapper for
          `DeepCut <https://github.com/rkcosmos/deepcut>`_,
          learning-based approach
        * *icu* - wrapper for a word tokenizer in
          `PyICU <https://gitlab.pyicu.org/main/pyicu>`_,
          from International Components for Unicode (ICU),
          dictionary-based approach
        * *longest* - dictionary-based approach, longest matching
        * *mm* (alias *multi_cut*) - "multi-cut",
          dictionary-based approach, maximum matching
        * *nercut* - named entity tagger-based approach, combining
          words that are parts of the same named entity
        * *newmm* (default, alias *onecut*) - "new multi-cut",
          dictionary-based approach, maximum matching,
          constrained by Thai Character Cluster (TCC) boundaries
          with improved TCC rules
        * *newmm-safe* - newmm with a mechanism to avoid long
          processing time for text with continuously ambiguous
          breaking points
        * *nlpo3* - wrapper for a word tokenizer in
          `nlpO3 <https://github.com/PyThaiNLP/nlpo3>`_,
          adaptation of newmm in Rust (2.5x faster)
        * *oskut* - wrapper for
          `OSKut <https://github.com/mrpeerat/OSKut>`_,
          Out-of-domain StacKed cut for Word Segmentation
        * *sefr_cut* - wrapper for
          `SEFR CUT <https://github.com/mrpeerat/SEFR_CUT>`_,
          Stacked Ensemble Filter and Refine for Word Segmentation
        * *tltk* - wrapper for
          `TLTK <https://pypi.org/project/tltk/>`_,
          maximum collocation approach

    :param pythainlp.util.Trie custom_dict: dictionary trie
        (some engines do not support this)
    :param bool keep_whitespace: True to keep whitespace, a common
        marker for end of phrase in Thai; otherwise omit whitespace
    :param bool join_broken_num: True to rejoin formatted numbers
        that a tokenizer could wrongly split (e.g., times and
        IP addresses); otherwise leave them as split
    :return: list of words
    :rtype: list[str]

    :Note:
        * The ``custom_dict`` parameter works only with the *longest*,
          *mm*, *newmm*, and *newmm-safe* engines.
        * The built-in tokenizers (*longest*, *mm*, *newmm*, and
          *newmm-safe*) are thread-safe.
        * The wrappers of external tokenizers are designed to be
          thread-safe, but thread-safety depends on the external tokenizer.
        * **WARNING**: When using ``custom_dict`` in a multi-threaded
          environment, do NOT modify the trie (with its add or remove
          methods) while tokenization is in progress. The trie is not
          thread-safe for concurrent modification. Create the dictionary
          before starting threads, and only read from it during
          tokenization.

    :Example:

    Tokenize text with different tokenizers:

        >>> from pythainlp.tokenize import word_tokenize
        >>> text = "โอเคบ่พวกเรารักภาษาบ้านเกิด"
        >>> word_tokenize(text, engine="newmm")
        ['โอเค', 'บ่', 'พวกเรา', 'รัก', 'ภาษา', 'บ้านเกิด']
        >>> word_tokenize(text, engine="attacut")  # doctest: +SKIP
        ['โอเค', 'บ่', 'พวกเรา', 'รัก', 'ภาษา', 'บ้านเกิด']

    Tokenize text with whitespace omitted:

        >>> text = "วรรณกรรม ภาพวาด และการแสดงงิ้ว "
        >>> word_tokenize(text, engine="newmm")
        ['วรรณกรรม', ' ', 'ภาพวาด', ' ', 'และ', 'การแสดง', 'งิ้ว', ' ']
        >>> word_tokenize(text, engine="newmm", keep_whitespace=False)
        ['วรรณกรรม', 'ภาพวาด', 'และ', 'การแสดง', 'งิ้ว']

    Join broken formatted numeric (e.g. time, decimals, IP addresses):

        >>> text = "เงิน1,234บาท19:32น 127.0.0.1"
        >>> word_tokenize(
        ...     text, engine="attacut", join_broken_num=False
        ... )  # doctest: +SKIP
        ['เงิน', '1', ',', '234', 'บาท', '19', ':', '32น', ' ', '127', '.', '0', '.', '0', '.', '1']
        >>> word_tokenize(
        ...     text, engine="attacut", join_broken_num=True
        ... )  # doctest: +SKIP
        ['เงิน', '1,234', 'บาท', '19:32น', ' ', '127.0.0.1']

    Tokenize with default and custom dictionaries:

        >>> from pythainlp.corpus.common import thai_words  # doctest: +SKIP
        >>> from pythainlp.tokenize import dict_trie  # doctest: +SKIP
        >>> text = "ชินโซ อาเบะ เกิด 21 กันยายน"
        >>> word_tokenize(text, engine="newmm")
        ['ชิน', 'โซ', ' ', 'อา', 'เบะ', ' ', 'เกิด', ' ', '21', ' ', 'กันยายน']
        >>> custom_dict_japanese_name = set(thai_words())  # doctest: +SKIP
        >>> custom_dict_japanese_name.add("ชินโซ")  # doctest: +SKIP
        >>> custom_dict_japanese_name.add("อาเบะ")  # doctest: +SKIP
        >>> trie = dict_trie(
        ...     dict_source=custom_dict_japanese_name
        ... )  # doctest: +SKIP
        >>> word_tokenize(
        ...     text, engine="newmm", custom_dict=trie
        ... )  # doctest: +SKIP
        ['ชินโซ', ' ', 'อาเบะ', ' ', 'เกิด', ' ', '21', ' ', 'กันยายน']
    """
    if not text or not isinstance(text, str):
        return []

    if custom_dict is None:
        custom_dict = Trie([])

    if custom_dict and engine in WORD_ENGINES_WITHOUT_CUSTOM_DICT:
        raise NotImplementedError(
            f"The {engine} engine does not support custom dictionaries."
        )

    segments = get_engine(WORD_ENGINES, engine)(text, custom_dict)

    postprocessors = []
    if join_broken_num:
        postprocessors.append(rejoin_formatted_num)

    if not keep_whitespace:
        postprocessors.append(strip_whitespace)

    return apply_postprocessors(segments, postprocessors)


def indices_words(words: list[str]) -> list[tuple[int, int]]:
    """
    Convert a list of words to a list of character index pairs.

    The function returns the start and end character indices of each word
    in the original text.

    :param list[str] words: list of words
    :return: list of (start_index, end_index) pairs, one per word
    :rtype: list[tuple[int, int]]

    :Example:

        >>> from pythainlp.tokenize.core import indices_words
        >>> indices_words(["สวัสดี", "ครับ"])
        [(0, 5), (6, 9)]
        >>> indices_words(["hello", "world"])
        [(0, 4), (5, 9)]
    """
    indices = []
    start_index = 0
    for word in words:
        end_index = start_index + len(word) - 1
        indices.append((start_index, end_index))
        start_index += len(word)

    return indices


def map_indices_to_words(
    index_list: list[tuple[int, int]], sentences: list[str]
) -> list[list[str]]:
    """
    Map character index pairs to words in sentences.

    The function extracts the words that the index pairs point to
    from the sentences.

    :param list[tuple[int, int]] index_list: list of
        (start_index, end_index) pairs
    :param list[str] sentences: list of sentences
    :return: list of sentences, each a list of extracted words
    :rtype: list[list[str]]

    :Example:

        >>> from pythainlp.tokenize.core import map_indices_to_words
        >>> indices = [(0, 5), (6, 9)]
        >>> sentences = ["สวัสดีครับ"]
        >>> map_indices_to_words(indices, sentences)
        [['สวัสดี', 'ครับ']]
    """
    result = []
    c = deque(index_list)
    n_sum = 0
    for sentence in sentences:
        words = sentence
        sentence_result = []
        while c:
            start, end = c[0]
            if start > n_sum + len(words) - 1:
                break
            c.popleft()
            word = sentence[start - n_sum : end + 1 - n_sum]
            sentence_result.append(word)

        result.append(sentence_result)
        n_sum += len(words)
    return result


def sent_tokenize(
    text: Union[str, list[str]],
    engine: str = DEFAULT_SENT_TOKENIZE_ENGINE,
    keep_whitespace: bool = True,
) -> Union[list[str], list[list[str]]]:
    """
    Tokenize text into sentences.

    The text can be a string or a list of words.

    :param text: text, or list of words, to be tokenized
    :type text: Union[str, list[str]]
    :param str engine: name of the sentence tokenizer engine.
        Options:

        * *crfcut* - (default) split by a CRF trained on the TED dataset
        * *thaisum* - sentence segmentor from
          Nakhun Chumpolsathien, 2020
        * *tltk* - split by `TLTK <https://pypi.org/project/tltk/>`_
        * *wtp* - split by
          `wtpsplit <https://github.com/bminixhofer/wtpsplit>`_.
          Supports many model sizes:
          ``wtp`` uses the mini model (default),
          ``wtp-tiny`` uses ``wtp-bert-tiny``,
          ``wtp-mini`` uses ``wtp-bert-mini``,
          ``wtp-base`` uses ``wtp-canine-s-1l``,
          ``wtp-large`` uses ``wtp-canine-s-12l``
        * *whitespace+newline* - split by whitespace and newline
        * *whitespace* - split by whitespace,
          using the regular expression ``r" +"``

    :param bool keep_whitespace: True to keep whitespace;
        otherwise omit whitespace
    :return: list of sentences
    :rtype: Union[list[str], list[list[str]]]

    :Example:

    Split the text based on *whitespace*:

        >>> from pythainlp.tokenize import sent_tokenize
        >>> sentence_1 = "ฉันไปประชุมเมื่อวันที่ 11 มีนาคม"
        >>> sent_tokenize(sentence_1, engine="whitespace")
        ['ฉันไปประชุมเมื่อวันที่', '11', 'มีนาคม']

    Split the text based on *whitespace* and *newline*:

        >>> sent_tokenize(sentence_1, engine="whitespace+newline")
        ['ฉันไปประชุมเมื่อวันที่', '11', 'มีนาคม']

    Split the text using CRF trained on TED dataset:

        >>> sent_tokenize(sentence_1, engine="crfcut")  # doctest: +SKIP
        ['ฉันไปประชุมเมื่อวันที่ 11 มีนาคม']
    """
    if not text or not isinstance(text, (str, list)):
        return []

    if isinstance(text, list):
        return _sent_tokenize_words(text, engine, keep_whitespace)

    segments = segment_sentences(str(text), engine)
    if not keep_whitespace:
        segments = strip_whitespace(segments)
    return segments


def _sent_tokenize_words(
    words: list[str], engine: str, keep_whitespace: bool
) -> list[list[str]]:
    """
    Group a list of words into sentences.

    :param list[str] words: list of words
    :param str engine: name of the sentence tokenizer engine
    :param bool keep_whitespace: True to keep whitespace;
        otherwise omit whitespace
    :return: list of sentences, each a list of words
    :rtype: list[list[str]]
    """
    try:
        original_text = "".join(words)
    except TypeError:
        return []

    is_separator = find_engine(_SENT_SEPARATORS, engine)
    if is_separator is not None:
        return _split_at_separators(words, is_separator)

    segments = segment_sentences(original_text, engine)
    if engine == "crfcut":
        # BUG-LEDGER: sent-tokenize-crfcut-segments
        # The crfcut result is not used; all words go in one sentence.
        return [list(words)]

    sentences = _group_words(words, segments)
    if not keep_whitespace:
        sentences = [_strip_sentence(sentence) for sentence in sentences]
    return [sentence for sentence in sentences if sentence]


def _group_words(words: list[str], segments: list[str]) -> list[list[str]]:
    """
    Group whole words into the sentences found by an engine.

    Only non-whitespace characters are counted, as an engine may strip its
    sentences. A word belongs to the sentence in which it starts.
    Whitespace between two sentences belongs to the first one.

    :param list[str] words: list of words
    :param list[str] segments: sentences returned by the engine
    :return: list of sentences, each a list of words
    :rtype: list[list[str]]
    """
    sentences: list[list[str]] = []
    start = 0  # first word of the sentence
    position = 0  # non-whitespace characters in the words so far
    sentence_end = 0
    for segment in segments[:-1]:
        sentence_end += len("".join(segment.split()))
        i = start
        while i < len(words) and (
            position < sentence_end or not words[i].strip()
        ):
            position += len("".join(words[i].split()))
            i += 1
        sentences.append(words[start:i])
        start = i
    sentences.append(words[start:])
    return sentences


def _strip_sentence(words: list[str]) -> list[str]:
    """
    Strip spaces from both ends of a sentence, as for text input.

    :param list[str] words: words of a sentence
    :return: words without the spaces at both ends
    :rtype: list[str]
    """
    start, end = 0, len(words)
    while start < end and not words[start].strip(" "):
        start += 1
    while start < end and not words[end - 1].strip(" "):
        end -= 1
    words = words[start:end]
    if words:
        words[0] = words[0].lstrip(" ")
        words[-1] = words[-1].rstrip(" ")
    return words


def _is_space_separator(word: str) -> bool:
    return " " in word and not _RE_WORD_CHAR.search(word)


def _is_whitespace_separator(word: str) -> bool:
    return bool(_RE_WHITESPACE.search(word)) and not _RE_WORD_CHAR.search(word)


# Sentence tokenizers that split a list of words at separator words.
# Keep the names in step with the whitespace engines in SENT_ENGINES.
_SENT_SEPARATORS: EngineTable[Callable[[str], bool]] = (
    (("whitespace",), _is_space_separator),
    (("whitespace+newline",), _is_whitespace_separator),
)


def _split_at_separators(
    words: list[str], is_separator: Callable[[str], bool]
) -> list[list[str]]:
    """
    Split a list of words into sentences at separator words.

    :param list[str] words: list of words
    :param is_separator: function that tells whether a word is a separator
    :return: list of sentences, each a list of words
    :rtype: list[list[str]]
    """
    result: list[list[str]] = []
    sentence: list[str] = []
    for i, w in enumerate(words):
        if is_separator(w):
            if not sentence:
                continue
            result.append(sentence)
            sentence = []
        else:
            sentence.append(w)
        if i + 1 == len(words) and sentence:
            result.append(sentence)
    return result


def paragraph_tokenize(
    text: str,
    engine: str = "wtp-mini",
    paragraph_threshold: float = 0.5,
    style: str = "newline",
) -> list[list[str]]:
    """
    Tokenize text into paragraphs.

    :param str text: text to be tokenized
    :param str engine: name of the paragraph tokenizer engine.
        Options:

        * *wtp* - split by
          `wtpsplit <https://github.com/bminixhofer/wtpsplit>`_.
          Supports many model sizes:
          ``wtp`` uses the mini model (default),
          ``wtp-tiny`` uses ``wtp-bert-tiny``,
          ``wtp-mini`` uses ``wtp-bert-mini``,
          ``wtp-base`` uses ``wtp-canine-s-1l``,
          ``wtp-large`` uses ``wtp-canine-s-12l``

    :param float paragraph_threshold: threshold for paragraph boundaries
    :param str style: paragraph style passed to the engine,
        ``"newline"`` (default) or ``"opus100"``
    :return: list of paragraphs, each a list of sentences
    :rtype: list[list[str]]
    :raises ValueError: if the engine is unknown

    :Example:

    Split the text based on *wtp*:

        >>> from pythainlp.tokenize import paragraph_tokenize  # doctest: +SKIP
        >>> sent = (  # doctest: +SKIP
        ...     "(1) บทความนี้ผู้เขียนสังเคราะห์ขึ้นมาจากผลงานวิจัยที่เคยทำมาในอดีต"
        ...     + "  มิได้ทำการศึกษาค้นคว้าใหม่อย่างกว้างขวางแต่อย่างใด"
        ...     + " จึงใคร่ขออภัยในความบกพร่องทั้งปวงมา ณ ที่นี้"
        ... )
        >>> paragraph_tokenize(sent)  # doctest: +SKIP
        [['(1) '], ['บทความนี้ผู้เขียนสังเคราะห์ขึ้นมาจากผลงานวิจัยที่เคยทำมาในอดีต  ', 'มิได้ทำการศึกษาค้นคว้าใหม่อย่างกว้างขวางแต่อย่างใด ', 'จึงใคร่ขออภัยในความบกพร่องทั้งปวงมา ', 'ณ ที่นี้']]
    """
    if not engine.startswith("wtp"):
        engine_not_found(engine)

    size = wtp_size(engine)
    from pythainlp.tokenize.wtsplit import tokenize as segment

    segments = segment(
        text,
        size=size,
        tokenize="paragraph",
        paragraph_threshold=paragraph_threshold,
        style=style,
    )
    return cast("list[list[str]]", segments)


def subword_tokenize(
    text: str,
    engine: str = DEFAULT_SUBWORD_TOKENIZE_ENGINE,
    keep_whitespace: bool = True,
) -> list[str]:
    """
    Tokenize text into subwords, units smaller than syllables.

    The function tokenizes text into inseparable units of contiguous Thai
    characters, namely Thai Character Clusters (TCCs). See
    https://www.researchgate.net/publication/2853284_Character_Cluster_Based_Thai_Information_Retrieval

    TCCs are units based on Thai spelling features. A TCC cannot be
    separated any further, such as 'ก็', 'จะ', 'ไม่', and 'ฝา'.
    If the units are separated, they cannot be spelled out.
    The function applies TCC rules to tokenize the text into
    the smallest units.

    For example, the function tokenizes the word 'ขนมชั้น'
    into 'ข', 'น', 'ม', and 'ชั้น'.

    :param str text: text to be tokenized
    :param str engine: name of the subword tokenizer engine.
        Options:

        * *dict* - newmm word tokenizer with a syllable dictionary
        * *etcc* - Enhanced Thai Character Cluster (Inrut et al. 2001)
        * *han_solo* - CRF syllable tokenizer for Thai that can work
          in the Thai social media domain. See
          `PyThaiNLP/Han-solo <https://github.com/PyThaiNLP/Han-solo>`_
        * *phayathai* - tokenizer from the PhayaThaiBERT model
        * *ssg* - CRF syllable tokenizer for Thai. See
          `ponrawee/ssg <https://github.com/ponrawee/ssg>`_
        * *tcc* (default) - Thai Character Cluster
          (Theeramunkong et al. 2000)
        * *tcc_p* - Thai Character Cluster with improved rules
          used in newmm
        * *tltk* - syllable tokenizer from tltk. See
          `tltk <https://pypi.org/project/tltk/>`_
        * *wangchanberta* - SentencePiece from the WangChanBERTa model

    :param bool keep_whitespace: True to keep whitespace;
        otherwise omit whitespace
    :return: list of subwords
    :rtype: list[str]

    :Example:

    Tokenize text into subwords based on *tcc*:

        >>> from pythainlp.tokenize import subword_tokenize
        >>> text_1 = "ยุคเริ่มแรกของ ราชวงศ์หมิง"
        >>> text_2 = "ความแปลกแยกและพัฒนาการ"
        >>> subword_tokenize(text_1, engine="tcc")
        ['ยุ', 'ค', 'เริ่ม', 'แร', 'ก', 'ข', 'อ', 'ง', ' ', 'รา', 'ช', 'วงศ์', 'ห', 'มิ', 'ง']
        >>> subword_tokenize(text_2, engine="tcc")
        ['ค', 'วา', 'ม', 'แป', 'ล', 'ก', 'แย', 'ก', 'และ', 'พั', 'ฒ', 'นา', 'กา', 'ร']

    Tokenize text into subwords based on *etcc*:

        >>> subword_tokenize(text_1, engine="etcc")
        ['ยุ', 'ค', 'เริ่', 'ม', 'แร', 'ก', 'ข', 'อ', 'ง', ' ', 'รา', 'ช', 'ว', 'งศ์', 'ห', 'มิง']
        >>> subword_tokenize(text_2, engine="etcc")
        ['ค', 'วา', 'ม', 'แป', 'ล', 'ก', 'แย', 'ก', 'และ', 'พัฒ', 'นา', 'กา', 'ร']

    Tokenize text into subwords based on *wangchanberta*:

        >>> subword_tokenize(text_1, engine="wangchanberta")  # doctest: +SKIP
        ['▁', 'ยุค', 'เริ่มแรก', 'ของ', '▁', 'ราชวงศ์', 'หมิง']
        >>> subword_tokenize(text_2, engine="wangchanberta")  # doctest: +SKIP
        ['▁ความ', 'แปลก', 'แยก', 'และ', 'พัฒนาการ']
    """
    if not text or not isinstance(text, str):
        return []

    segments = get_engine(SUBWORD_ENGINES, engine)(text)

    if not keep_whitespace:
        segments = strip_whitespace(segments)

    return segments


def syllable_tokenize(
    text: str,
    engine: str = DEFAULT_SYLLABLE_TOKENIZE_ENGINE,
    keep_whitespace: bool = True,
) -> list[str]:
    """
    Tokenize text into syllables.

    The function tokenizes text into inseparable units of Thai syllables.

    :param str text: text to be tokenized
    :param str engine: name of the syllable tokenizer engine.
        Options:

        * *dict* - newmm word tokenizer with a syllable dictionary
        * *han_solo* - (default) CRF syllable tokenizer for Thai that can
          work in the Thai social media domain. See
          `PyThaiNLP/Han-solo <https://github.com/PyThaiNLP/Han-solo>`_
        * *ssg* - CRF syllable tokenizer for Thai. See
          `ponrawee/ssg <https://github.com/ponrawee/ssg>`_
        * *tltk* - syllable tokenizer from tltk. See
          `tltk <https://pypi.org/project/tltk/>`_

    :param bool keep_whitespace: True to keep whitespace;
        otherwise omit whitespace
    :return: list of syllables
    :rtype: list[str]
    :raises ValueError: if the engine is unknown

    :Example:

        >>> from pythainlp.tokenize import syllable_tokenize
        >>> syllable_tokenize("สวัสดีครับ", engine="dict")
        ['สวัส', 'ดี', 'ครับ']
        >>> syllable_tokenize("ประเทศไทย", engine="dict")
        ['ประ', 'เทศ', 'ไทย']
    """
    if engine not in SYLLABLE_ENGINES:
        engine_not_found(engine)
    return subword_tokenize(
        text=text, engine=engine, keep_whitespace=keep_whitespace
    )


def display_cell_tokenize(text: str) -> list[str]:
    """
    Tokenize Thai text into display cells.

    The function does not split tone marks from their base characters.

    :param str text: text to be tokenized
    :return: list of display cells
    :rtype: list[str]

    :Example:

    Tokenize Thai text into display cells:

        >>> from pythainlp.tokenize import display_cell_tokenize
        >>> text = "แม่น้ำอยู่ที่ไหน"
        >>> display_cell_tokenize(text)
        ['แ', 'ม่', 'น้ํ', 'า', 'อ', 'ยู่', 'ที่', 'ไ', 'ห', 'น']
    """
    if not text or not isinstance(text, str):
        return []

    display_cells = []
    current_cell = ""
    text = text.replace("ำ", "ํา")

    for char in text:
        if re.match(r"[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]", char):
            current_cell += char
        else:
            if current_cell:
                display_cells.append(current_cell)
            current_cell = char

    if current_cell:
        display_cells.append(current_cell)

    return display_cells


class Tokenizer:
    """
    Bundle a custom dictionary and a word tokenizer engine in one object.

    This class allows users to pre-define a custom dictionary along with
    an engine. It wraps both :func:`pythainlp.tokenize.word_tokenize`
    and :func:`pythainlp.util.dict_trie`.

    :Example:

    Tokenizer object instantiated with :class:`pythainlp.util.Trie`:

        >>> from pythainlp.tokenize import Tokenizer  # doctest: +SKIP
        >>> from pythainlp.corpus.common import thai_words  # doctest: +SKIP
        >>> from pythainlp.util import dict_trie  # doctest: +SKIP
        >>> custom_words_list = set(thai_words())  # doctest: +SKIP
        >>> custom_words_list.add("อะเฟเซีย")  # doctest: +SKIP
        >>> custom_words_list.add("Aphasia")  # doctest: +SKIP
        >>> trie = dict_trie(dict_source=custom_words_list)  # doctest: +SKIP
        >>> text = "อะเฟเซีย (Aphasia*) เป็นอาการผิดปกติของการพูด"  # doctest: +SKIP
        >>> _tokenizer = Tokenizer(
        ...     custom_dict=trie, engine="newmm"
        ... )  # doctest: +SKIP
        >>> _tokenizer.word_tokenize(text)  # doctest: +SKIP
        ['อะเฟเซีย', ' ', '(', 'Aphasia', ')', ' ', 'เป็น', 'อาการ', 'ผิดปกติ', 'ของ', 'การ', 'พูด']

    Tokenizer object instantiated with a list of words:

        >>> text = "อะเฟเซีย (Aphasia) เป็นอาการผิดปกติของการพูด"  # doctest: +SKIP
        >>> _tokenizer = Tokenizer(
        ...     custom_dict=list(thai_words()), engine="newmm"
        ... )  # doctest: +SKIP
        >>> _tokenizer.word_tokenize(text)  # doctest: +SKIP
        ['อะ', 'เฟเซีย', ' ', '(', 'Aphasia', ')', ' ', 'เป็น', 'อาการ', 'ผิดปกติ', 'ของ', 'การ', 'พูด']

    Tokenizer object instantiated with a file path containing a list of
    words separated with *newline* and explicitly setting a new tokenizer
    after initiation:

        >>> PATH_TO_CUSTOM_DICTIONARY = (
        ...     "./custom_dictionary.txt"  # doctest: +SKIP
        ... )
        >>> with open(
        ...     PATH_TO_CUSTOM_DICTIONARY, "w", encoding="utf-8"
        ... ) as f:  # doctest: +SKIP
        ...     f.write("อะเฟเซีย\\nAphasia\\nผิด\\nปกติ")
        >>> text = "อะเฟเซีย (Aphasia) เป็นอาการผิดปกติของการพูด"  # doctest: +SKIP
        >>> _tokenizer = Tokenizer(  # doctest: +SKIP
        ...     custom_dict=PATH_TO_CUSTOM_DICTIONARY, engine="attacut"
        ... )
        >>> _tokenizer.word_tokenize(text)  # doctest: +SKIP
        ['อะเฟเซีย', ' ', '(', 'Aphasia', ')', ' ', 'เป็น', 'อาการ', 'ผิด', 'ปกติ', 'ของ', 'การ', 'พูด']
        >>> _tokenizer.set_tokenize_engine(engine="newmm")  # doctest: +SKIP
        >>> _tokenizer.word_tokenize(text)  # doctest: +SKIP
        ['อะเฟเซีย', ' ', '(', 'Aphasia', ')', ' ', 'เป็นอาการ', 'ผิด', 'ปกติ', 'ของการพูด']
    """

    def __init__(
        self,
        custom_dict: Union[Trie, Iterable[str], str, None] = None,
        engine: str = "newmm",
        keep_whitespace: bool = True,
        join_broken_num: bool = True,
    ) -> None:
        """
        Initialize the tokenizer object.

        :param custom_dict: file path, list of words to create a trie
            from, or :class:`pythainlp.util.Trie` object
        :type custom_dict: Union[pythainlp.util.Trie, Iterable[str], str,
            None]
        :param str engine: name of the word tokenizer engine
            (*newmm*, *mm*, *longest*, or *deepcut*)
        :param bool keep_whitespace: True to keep whitespace, a common
            marker for end of phrase in Thai; otherwise omit whitespace
        :param bool join_broken_num: True to rejoin formatted numbers
            that a tokenizer could wrongly split; otherwise leave them
            as split
        :raises NotImplementedError: if the engine is not supported
        """
        self.__trie_dict: Trie = Trie([])
        if custom_dict:
            self.__trie_dict = dict_trie(custom_dict)
        else:
            self.__trie_dict = word_dict_trie()
        self.__engine: str = engine
        if self.__engine not in ["newmm", "mm", "longest", "deepcut"]:
            raise NotImplementedError(
                "The Tokenizer class does not support "
                f"{self.__engine} for custom tokenizer."
            )
        self.__keep_whitespace: bool = keep_whitespace
        self.__join_broken_num: bool = join_broken_num

    def word_tokenize(self, text: str) -> list[str]:
        """
        Tokenize text into words.

        :param str text: text to be tokenized
        :return: list of words
        :rtype: list[str]

        :Example:

            >>> from pythainlp.tokenize import Tokenizer
            >>> tokenizer = Tokenizer()
            >>> tokenizer.word_tokenize("สวัสดีครับ")
            ['สวัสดี', 'ครับ']
        """
        return word_tokenize(
            text,
            custom_dict=self.__trie_dict,
            engine=self.__engine,
            keep_whitespace=self.__keep_whitespace,
            join_broken_num=self.__join_broken_num,
        )

    def set_tokenize_engine(self, engine: str) -> None:
        """
        Set the word tokenizer engine.

        :param str engine: name of the word tokenizer engine
            (*newmm*, *mm*, *longest*, or *deepcut*)

        :Example:

            >>> from pythainlp.tokenize import Tokenizer
            >>> tokenizer = Tokenizer()
            >>> tokenizer.set_tokenize_engine("newmm")
            >>> tokenizer.word_tokenize("สวัสดีครับ")
            ['สวัสดี', 'ครับ']
        """
        self.__engine = engine

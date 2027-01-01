# SPDX-FileCopyrightText: 2016-2026 PyThaiNLP Project
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

import time
import unittest

from pythainlp.tokenize import (
    Tokenizer,
    display_cell_tokenize,
    etcc,
    longest,
    multi_cut,
    newmm,
    paragraph_tokenize,
    sent_tokenize,
    ssg,
    subword_tokenize,
    syllable_tokenize,
    tcc,
    tcc_p,
    word_detokenize,
    word_dict_trie,
    word_tokenize,
)
from pythainlp.util import dict_trie

from ..test_helpers import assert_segment_handles_none_and_empty

TEXT_1 = "หมอนทองตากลมหูว์MBK39 :.ฉฺ๐๐๓-#™±"
TEXT_2 = "ทดสอบ"

LONG_TEXT = (
    "ไต้หวัน (แป่ะเอ๋ยี้: Tâi-oân; ไต่อวัน) หรือ ไถวาน "
    "(อักษรโรมัน: Taiwan; จีนตัวย่อ: 台湾; จีนตัวเต็ม: 臺灣/台灣; พินอิน: "
    "Táiwān; ไถวาน) หรือชื่อทางการว่า สาธารณรัฐจีน (จีนตัวย่อ: 中华民国; "
    "จีนตัวเต็ม: 中華民國; พินอิน: Zhōnghuá "
    "Mínguó) เป็นรัฐในทวีปเอเชียตะวันออก[7][8][9] ปัจจุบันประกอบด้วย"
    "เกาะใหญ่ 5 แห่ง คือ จินเหมิน (金門), ไต้หวัน, เผิงหู (澎湖), หมาจู่ "
    "(馬祖), และอูชิว (烏坵) กับทั้งเกาะเล็กเกาะน้อยอีกจำนวนหนึ่ง "
    'ท้องที่ดังกล่าวเรียกรวมกันว่า "พื้นที่ไต้หวัน" (臺灣地區)\n'
    "ไต้หวันด้านตะวันตกติดกับจีนแผ่นดินใหญ่ ด้านตะวันออกและตะวันออก"
    "เฉียงเหนือติดกับญี่ปุ่น และด้านใต้ติดกับฟิลิปปินส์ กรุงไทเปเป็น"
    "เมืองหลวง ส่วนไทเปใหม่เป็นเขตปกครองที่จัดตั้งขึ้นใหม่ กินพื้นที่"
    "กรุงไทเปและเป็นเขตซึ่งประชากรหนาแน่นที่สุดในเวลานี้\n"
    "เกาะไต้หวันเดิมเป็นที่อยู่ของชนพื้นเมือง และมีชาวจีนจากแผ่นดิน"
    "ใหญ่เข้ามาอาศัยร่วมด้วย จนกระทั่งชาววิลันดาและสเปนเดินทางเข้า"
    "มาในยุคสำรวจเมื่อศตวรรษที่ 17 และมาตั้งบ้านเรือนกลายเป็นนิคม"
    "ใหญ่โต ต่อมาปี 1662 ราชวงศ์หมิงในแผ่นดินใหญ่ถูกราชวงศ์ชิงแทนที่ "
    "เจิ้ง เฉิงกง (鄭成功) ขุนศึกหมิง รวมกำลังหนีมาถึงเกาะไต้หวัน "
    "และรุกไล่ฝรั่งออกไปได้อย่างราบคาบ เขาจึงตั้งราชอาณาจักรตงหนิง "
    '(東寧) ขึ้นบนเกาะเพื่อ "โค่นชิงฟื้นหมิง" แต่ในปี 1683 ราชวงศ์'
    "ชิงปราบปรามอาณาจักรตงหนิงและเข้าครอบครองไต้หวันเป็นผลสำเร็จ "
    "ไต้หวันจึงกลายเป็นมณฑลหนึ่งของจีน อย่างไรก็ดี ความบาดหมางระหว่าง"
    "จีนกับญี่ปุ่นเป็นเหตุให้ญี่ปุ่นได้ไต้หวันไปในปี 1895\n"
    "ก่อนเสียไต้หวันคืนแก่จีนหลังสงครามโลกครั้งที่สอง ช่วงนั้น มีการ"
    "เปลี่ยนแปลงการปกครองในจีน พรรคก๊กมินตั๋ง ได้เป็นใหญ่ "
    "แต่ไม่นานก็เสียทีให้แก่พรรคคอมมิวนิสต์จีน พรรคก๊กมินตั๋งจึงหนี"
    "มายังเกาะไต้หวันและสถาปนาสาธารณรัฐจีนขึ้นบนเกาะแยกต่างหาก "
    "ส่วนฝ่ายคอมมิวนิสต์จีนที่เป็นฝ่ายได้รับชัยชนะได้สถาปนาสาธารณรัฐ"
    "ประชาชนจีนบนแผ่นดินใหญ่ อย่างไรก็ดี จีนยังคงถือว่า ไต้หวันเป็น"
    "มณฑลหนึ่งของตน และไต้หวันเองก็ยังมิได้รับการยอมรับจากนานาชาติ"
    "ว่าเป็นประเทศเอกราชมาจนบัดนี้\n"
    "ในช่วงทศวรรษ 1980 ถึงต้นทศวรรษ 1990 การเมืองการปกครอง"
    "สาธารณรัฐจีน (ไต้หวัน) เจริญรุ่งเรืองจนเป็นประชาธิปไตยที่มีพรรค"
    "การเมืองหลายพรรคและมีการเลือกตั้งทั่วหน้า ในช่วงกลางศตวรรษที่ "
    "20 เศรษฐกิจไต้หวันงอกงามอย่างรวดเร็ว ไต้หวันจึงกลายเป็นประเทศ"
    "พัฒนาแล้ว ได้ชื่อว่าเป็นหนึ่งในสี่เสือแห่งเอเชีย มีอุตสาหกรรม"
    "ล้ำหน้า และมีเศรษฐกิจใหญ่โตเป็นอันดับที่ 19 ของโลก[11][12] "
    "อุตสาหกรรมที่ใช้เทคโนโลยีชั้นสูงของไต้หวันยังมีบทบาทสำคัญมากใน"
    "เศรษฐกิจโลก เป็นเหตุให้ไต้หวันได้เป็นสมาชิกองค์การการค้าโลกและ"
    "ความร่วมมือทางเศรษฐกิจเอเชีย-แปซิฟิก เสรีภาพของสื่อมวลชน เสรี"
    "ภาพทางเศรษฐกิจ การสาธารณสุข[13]การศึกษา และดัชนีการพัฒนามนุษย์ใน"
    "ไต้หวันยังได้รับการจัดอยู่ในอันดับสูงด้วย[14][4][15]\n"
    "สาธารณรัฐจีน มีลักษณะเป็นกลุ่มเกาะ ภูมิประเทศติดกับทะเล ไม่ติด"
    "กับประเทศใดเลย ห่างจากเกาะทางทิศเหนือและทิศตะวันตกเป็นสาธารณรัฐ"
    "ประชาชนจีน ทิศใต้เป็นประเทศฟิลิปปินส์และทะเลจีนใต้ ส่วนทิศ"
    "ตะวันออกเป็นมหาสมุทรแปซิฟิก\n"
    "ในปี ค.ศ. 1638 หลังการพ่ายแพ้ของหลานชายของเจิ้ง เฉิงกง "
    "จากการบุกโจมตีทางทัพเรือของราชวงศ์ชิงแมนจูที่นำทัพโดยชื่อ หลาง"
    "จากทางใต้ของมณฑลฝูเจี้ยน ทำให้ราชวงศ์ชิงผนวกยึดเกาะไต้หวันเป็น"
    "ส่วนหนึ่งสำเร็จ และวางไว้ภายใต้เขตอำนาจของมณฑลฝูเจี้ยน ราชสำนัก"
    "ราชวงศ์ชิงพยายามลดการละเมิดสิทธิ์และความไม่ลงรอยกันในพื้นที่โดย"
    "ออกกฎหมายเพื่อจัดการตรวจคนเข้าเมืองและเคารพสิทธิในที่ดินของชน"
    "พื้นเมืองไต้หวัน ผู้อพยพจากฝูเจี้ยนทางใต้ส่วนใหญ่ยังคงเดินทางไป"
    "ไต้หวัน เขตแดนระหว่างดินแดนที่เสียภาษีและสิ่งที่ถูกพิจารณาว่า"
    'เป็นดินแดน "เขตอันตราย" เปลี่ยนไปทางทิศตะวันออกโดยชาวพื้นเมือง'
    "บางคนเข้ารีตรับวัฒนธรรมแบบจีน ในขณะที่คนอื่นถอยกลับเข้าในภูเขา "
    "ในช่วงเวลานี้มีความขัดแย้งจำนวนมากระหว่างกลุ่มชาวฮั่นด้วยกันเอง"
    "จากภูมิภาคต่าง ๆ ของฝูเจี้ยนทางใต้โดยเฉพาะอย่างยิ่งระหว่างเฉวียน"
    "โจวกับฉางโจว และระหว่างฝูเจี้ยนตอนใต้และชาวพื้นเมืองไต้หวัน\n"
    "พ.ศ. 2454 (ค.ศ. 1911) การจลาจลอู่ฮั่นในประเทศจีน เป็นจุดเริ่มต้น"
    "การล่มสลายของราชวงศ์ชิง เมื่อพรรคคอมมิวนิสต์จีนเข้ามีอำนาจในจีน"
    "แผ่นดินใหญ่เมื่อ พ.ศ. 2492 (1949) พรรคก๊กมินตั๋ง พรรคการเมือง"
    "ชาตินิยมของจีนที่เป็นฝ่ายแพ้ก็พาผู้คนอพยพหนีออกจากแผ่นดินใหญ่มา"
    "ตั้งหลักที่ไต้หวัน เพื่อวางแผนกลับไปครองอำนาจในจีนต่อไป\n"
    "ชาวจีนมากกว่า 1 ล้าน 5 แสนคน อพยพตามมาอยู่ที่เกาะไต้หวันในยุคที่"
    "เหมา เจ๋อตง มีอำนาจเต็มที่ในจีนแผ่นดินใหญ่ ผู้นำของประเทศทั้งสอง"
    "จีนคือผู้นำพรรคคอมมิวนิสต์กับผู้นำสาธารณรัฐจีนบนเกาะไต้หวัน แย่ง"
    "กันเป็นกระบอกเสียงของประชาชนจีนในเวทีโลก แต่เสียงของนานาประเทศ"
    "ส่วนใหญ่เกรงอิทธิพลของจีนแผ่นดินใหญ่ จึงให้การยอมรับจีนแผ่นดิน"
    "ใหญ่มากกว่า\n"
    "ในปี พ.ศ. 2514 (ค.ศ. 1971) ก่อนที่นายพล เจียง ไคเช็ก"
    "(ภาษาจีน: 蔣中正) จะถึงอสัญกรรมไม่กี่ปี สาธารณรัฐจีนซึ่งเป็น"
    "ประเทศที่ร่วมก่อตั้งองค์การสหประชาชาติได้สูญเสียสมาชิกภาพใน"
    "ฐานะตัวแทนชาวจีนให้กับสาธารณรัฐประชาชนจีน ในปี พ.ศ. 2521 (1978)"
    "สหประชาชาติประกาศรับรองจีนเดียวคือจีนแผ่นดินใหญ่และตัดสัมพันธ์"
    "ทางการเมืองกับสาธารณรัฐจีน ทั้งสหรัฐอเมริกาก็ได้ถอนการรับรองว่า"
    "สาธารณรัฐจีนมีฐานะเป็นรัฐ ไต้หวันจึงกลายเป็นเพียงดินแดนที่จีน"
    "อ้างว่าเป็นส่วนหนึ่งของสาธารณรัฐประชาชนจีนตั้งแต่นั้นเป็นต้นมา\n"
    "เมื่อเจียง ไคเช็ก ถึงแก่อสัญกรรมในปี พ.ศ. 2518 (1975) ลูกชาย"
    "ที่ชื่อ เจี่ยง จิงกั๋ว ได้เป็นผู้สืบทอดการปกครอง"
    "ไต้หวันต่อและเริ่มกระบวนการ วางรากฐานไปสู่ประชาธิปไตย\n"
    "หลังจากที่ประธานาธิบดี เจียง จิงกั๋ว เสียชีวิต ไต้หวันจึงได้เข้า"
    "สู่ระบอบประชาธิปไตยเต็มรูปแบบ ประธานาธิบดีคนใหม่ ซึ่งเกิดใน"
    "ไต้หวัน ชื่อ หลี่ เติงฮุย ขึ้นบริหารประเทศ โดยการสนับสนุนของ"
    "เจี่ยง จิงกั๋ว ทั้งที่ หลี่ เติงฮุย นั้นเคลื่อนไหว"
    "สนับสนุนเอกราชไต้หวัน นาย รัฐบาลจีนที่ปักกิ่งได้ตั้ง"
    'ฉายาประธานาธิบดีไต้หวันคนใหม่ว่า "จิ้งจกปากหวาน" '
    "ช่วงเวลาที่นายหลี่ เติงฮุย เป็นประธานาธิบดี การเมืองของไต้หวัน"
    "เกิดการแตกแยกออกเป็น 3 ฝ่ายคือ 1) พวกก๊กมินตั๋ง ที่ต้องการกลับ"
    "ไปรวมประเทศกับจีนแผ่นดินใหญ่ (รวมจีนแผ่นดินใหญ่ภายใต้การปกครอง"
    "ของสาธารณรัฐจีน) 2) พวกที่ต้องการให้ไต้หวันเป็นประเทศอิสระไม่"
    "เกี่ยวข้องกับจีนแผ่นดินใหญ่ และ 3) พวกที่ต้องการดำรงฐานะของ"
    "ประเทศไว้ดังเดิมต่อไป\n"
    "ไต้หวันกับจีนแผ่นดินใหญ่นัดเจรจาหาทางออกของข้อขัดแย้งทางการเมือง"
    "ครั้งแรกที่สิงคโปร์เมื่อปี พ.ศ. 2536 (ค.ศ. 1993) แต่ปรากฏว่าจีน"
    "แผ่นดินใหญ่ประวิงเวลาลงนามในสัญญาหลายฉบับที่เป็นข้อตกลงร่วมกัน "
    "ทำให้ผลการเจรจาคราวนั้นไม่ก้าวหน้าไปถึงไหน ความสัมพันธ์ระหว่าง"
    "สองจีนเลวร้ายลงทุกที เมื่อประธานาธิบดี หลี่ เติงฮุย เดินทางไป"
    "เยือนสหรัฐอเมริกาและได้รับการยอมรับอย่างเอิกเกริก ทำให้จีนแผ่น"
    "ดินใหญ่ไม่พอใจอย่างมาก จึงข่มขวัญไต้หวันกับประเทศที่ให้การสนับ"
    "สนุนไต้หวัน ด้วยการทำการซ้อมรบขึ้นใกล้ ๆ เกาะไต้หวัน สหรัฐ"
    "อเมริกาออกมาแสดงอาการปกป้องคุ้มครองไต้หวันด้วยการส่งกำลังกอง"
    "เรือรบของสหรัฐฯ มาป้วนเปี้ยนอยู่ในน่านน้ำที่จีนซ้อมรบ\n"
    "ขณะที่โลกกำลังล่อแหลมกับสถานการณ์ที่ตึงเครียดในน่านน้ำจีนมาก"
    "ขึ้นทุกทีนั้น ไต้หวันก็จัดให้มีการเลือกตั้งครั้งใหม่ และในการ"
    "เลือกตั้งครั้งใหม่นั้นเอง ไต้หวันก็ได้นายหลี่ เติงฮุย เป็น"
    "ประธานาธิบดีอีกครั้ง\n"
    "ไต้หวันเข้าสู่สภาวะวิกฤต เมื่อเกิดแผ่นดินไหวครั้งร้ายแรงที่สุดใน"
    "ประวัติศาสตร์ในเดือนกันยายน พ.ศ. 2542 (ค.ศ. 1999) ทำให้ประชากร"
    "ส่วนมากที่เป็นชาวพื้นเมืองเสียชีวิตไป 2,000 คน ทั้งเมืองมีแต่"
    "เศษซากปรักหักพังจากภัยธรรมชาติ และช่วงนี้ไต้หวันต้องเผชิญความ"
    "ยากลำบาก จีนแผ่นดินใหญ่ก็เพิ่มความกดดันไม่ให้นานาชาติ"
    "เข้ามายุ่งเกี่ยวกับไต้หวันแม้ในยามคับขันเช่นนี้ โดยประกาศว่า "
    "หากมีประเทศใดจะเข้าไปให้ความช่วยเหลือไต้หวัน จะต้องได้รับอนุญาต"
    "จากจีนก่อน ซึ่งคำประกาศของจีนแผ่นดินใหญ่สวนทางกับเมตตาธรรมของ"
    "ประเทศทั่วโลกที่ต้องการให้ความช่วยเหลือไต้หวัน\n"
    "เดือนมีนาคม พ.ศ. 2543 (ค.ศ. 2000) มีการเลือกตั้งใหม่ในไต้หวัน "
    "ชาวไต้หวันเลือกผู้แทนจากพรรคประชาธิปไตยก้าวหน้า คือ นายเฉิน สุย"
    "เปี่ยน เป็นประธานาธิบดีคนใหม่ของไต้หวัน ผู้ประกาศนโยบายการเมือง"
    "แข็งกร้าวว่าไต้หวันต้องการแยกตัวเป็นอิสระจากจีนแผ่นดินใหญ่ ยุติ"
    "ยุคของพรรคชาตินิยมที่ยังฝักใฝ่แผ่นดินใหญ่อยู่ จีนแผ่นดินใหญ่จึง"
    "ถือว่าเป็นกบฏต่อการปกครองของจีน เพราะแต่ไหนแต่ไร ไต้หวันไม่เคย"
    "ประกาศอย่างเป็นทางการว่าเป็นประเทศอิสระแยกจากจีน และจีนพูดอยู่"
    "เสมอว่าไต้หวันเป็นเด็กในปกครองที่ค่อนข้างจะหัวดื้อและเกเร หาก"
    "ไต้หวันประกาศว่าเป็นอิสระจากจีนเมื่อใด จีนก็จะยกกำลังจัดการ"
    "กับไต้หวันทันที\n"
    "ในขณะที่ความสัมพันธ์ทางการเมืองระหว่างสองจีนในสายตาชาวโลก"
    "เลวร้ายลง จีนทั้งสองกลับมีการติดต่อทางการค้ากันมากขึ้น มีการ"
    "ผ่อนปรนอนุญาตให้ชาวไต้หวันเดินทางไปจีนแผ่นดินใหญ่เพื่อเยี่ยม"
    "ญาติได้ เกิดปรากฏการณ์สำคัญคือนักธุรกิจไต้หวันหอบเงินทุนกว่า "
    "20,000 ล้านดอลลาร์สหรัฐ ไปลงทุนดำเนินธุรกิจทางตอนใต้ของจีน"
    "แผ่นดินใหญ่ จนกระทั่งขณะนี้ชาวไต้หวันกลายเป็นนักลงทุนรายใหญ่"
    "เป็นลำดับ 2 ของจีน\n"
    "วันที่ 24 พฤษภาคม 2560 ศาลรัฐธรรมนูญวินิจฉัยว่ากฎหมายสมรส"
    "ปัจจุบันในเวลานั้น ละเมิดรัฐธรรมนูญ โดยปฏิเสธสิทธิสมรสของคู่รัก"
    "เพศเดียวกันชาวไต้หวัน ศาลวินิจฉัยว่าหากสภานิติบัญญัติไม่ผ่าน"
    "การแก้ไขกฎหมายที่เพียงพอต่อกฎหมายสมรสของไต้หวันภายในสองปี "
    "การสมรสเพศเดียวกันจะชอบด้วยกฎหมายโดยอัตโนมัติในไต้หวัน[17] "
    "วันที่ 17 พฤษภาคม 2562 สภานิติบัญญัติไต้หวันอนุมัติ"
    "ร่างกฎหมายทำให้การสมรสเพศเดียวกันชอบด้วยกฎหมาย"
    " ทำให้เป็นประเทศแรกในทวีปเอเชียที่ผ่านกฎหมายดังกล่าว[18][19]"
)

DANGER_TEXT_1 = (
    "ชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิชิ"
)

DANGER_TEXT_2 = (
    "ด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้าน"
    "หน้าด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้าน"
)

DANGER_TEXT_3 = (
    "ด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้านหน้า"
    "ด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้านหน้า"
    "ด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้านหน้าด้านหน้า"
    "ด้านหน้าด้านหน้าด้านกกกกกก"
    "กกกกกกกกกกกกกกกกกกกกกกกกกกกกกกกกกกกกกก"
)

SENT_1 = "ฉันไปโรงเรียน เธอไปโรงพยาบาล"
SENT_1_TOKS = ["ฉันไปโรงเรียน ", "เธอไปโรงพยาบาล"]
SENT_2 = "วันนี้ฉันกินข้าว และโดดเรียน"
SENT_2_TOKS = ["วันนี้ฉันกินข้าว และโดดเรียน"]
SENT_3 = (
    "(1) บทความนี้ผู้เขียนสังเคราะห์ขึ้นมา"
    "จากผลงานวิจัยที่เคยทำมาในอดีต"
    " มิได้ทำการศึกษาค้นคว้าใหม่อย่างกว้างขวางแต่อย่างใด"
    " จึงใคร่ขออภัยในความบกพร่องทั้งปวงมา ณ ที่นี้"
)
SENT_3_TOKS = [
    "(1) บทความนี้ผู้เขียนสังเคราะห์ขึ้นมา" + "จากผลงานวิจัยที่เคยทำมาในอดีต ",
    "มิได้ทำการศึกษาค้นคว้าใหม่อย่างกว้างขวางแต่อย่างใด ",
    "จึงใคร่ขออภัยในความบกพร่องทั้งปวงมา ณ ที่นี้",
]
SENT_4 = ["ผม", "กิน", "ข้าว", " ", "\n", "เธอ", "เล่น", "เกม"]


class DetokenizeTestCase(unittest.TestCase):
    """Detokenize and regrouping test cases."""

    def test_word_detokenize(self):
        self.assertIsInstance(word_detokenize(["ผม", "5"]), str)
        self.assertEqual(
            word_detokenize(["ผม", "เลี้ยง", "5", "ตัว"]), "ผมเลี้ยง 5 ตัว"
        )
        self.assertEqual(
            word_detokenize(["ผม", "เลี้ยง", " ", "5", "ตัว"], "list"),
            [["ผม", "เลี้ยง", " ", "5", " ", "ตัว"]],
        )
        self.assertEqual(
            word_detokenize(["ผม", "เลี้ยง", "5", "10", "ตัว", "ๆ", "คน", "ดี"]),
            "ผมเลี้ยง 5 10 ตัว ๆ คนดี",
        )
        self.assertEqual(
            word_detokenize(["ผม", "เลี้ยง", "5", "ตัว", " ", "ๆ", "คน", "ดี"]),
            "ผมเลี้ยง 5 ตัว ๆ คนดี",
        )
        self.assertEqual(
            word_detokenize(["ม่ายย", " ", "ผม", "เลี้ยง", "5", "ตัว"]),
            "ม่ายย ผมเลี้ยง 5 ตัว",
        )
        # Reproduce: empty strings in token list should not cause IndexError
        self.assertIsInstance(word_detokenize(["สวัสดี", "", "ครับ"]), str)
        self.assertIsInstance(word_detokenize(["hello", "", "world"]), str)
        self.assertIsInstance(word_detokenize([""]), str)
        # Empty list should not crash
        self.assertEqual(word_detokenize([]), "")

    def test_numeric_data_format(self):
        engines = ["newmm", "longest"]

        for engine in engines:
            self.assertIn(
                "127.0.0.1",
                word_tokenize("ไอพีของคุณคือ 127.0.0.1 ครับ", engine=engine),
            )

            tokens = word_tokenize(
                "เวลา 12:12pm มีโปรโมชั่น 11.11", engine=engine
            )
            self.assertTrue(
                any(value in tokens for value in ["12:12pm", "12:12"]),
                msg=f"{engine}: {tokens}",
            )
            self.assertIn("11.11", tokens)

            self.assertIn(
                "1,234,567.89",
                word_tokenize("รางวัลมูลค่า 1,234,567.89 บาท", engine=engine),
            )

            tokens = word_tokenize("อัตราส่วน 2.5:1 คือ 5:2", engine=engine)
            self.assertIn("2.5:1", tokens)
            self.assertIn("5:2", tokens)

        # Test join_broken_num parameter (defaults to True)
        # When True, numeric data should be preserved
        engine = "longest"
        self.assertIn(
            "127.0.0.1",
            word_tokenize(
                "ไอพีของคุณคือ 127.0.0.1 ครับ",
                engine=engine,
                join_broken_num=True,
            ),
        )
        # When False, numbers may be broken up
        self.assertNotIn(
            "127.0.0.1",
            word_tokenize(
                "ไอพีของคุณคือ 127.0.0.1 ครับ",
                engine=engine,
                join_broken_num=False,
            ),
        )
        self.assertNotIn(
            "1,234,567.89",
            word_tokenize(
                "รางวัลมูลค่า 1,234,567.89 บาท",
                engine=engine,
                join_broken_num=False,
            ),
        )


class TokenizeTestCase(unittest.TestCase):
    def test_Tokenizer(self):
        _tokenizer = Tokenizer(word_dict_trie())
        self.assertEqual(_tokenizer.word_tokenize(""), [])
        _tokenizer.set_tokenize_engine("longest")
        self.assertEqual(_tokenizer.word_tokenize(None), [])  # type: ignore[arg-type]

        _tokenizer = Tokenizer()
        self.assertEqual(_tokenizer.word_tokenize("ก"), ["ก"])
        with self.assertRaises(NotImplementedError):
            Tokenizer(engine="catcut888")

    def test_sent_tokenize(self):
        self.assertEqual(
            sent_tokenize("รักน้ำ  รักปลา  ", engine="whitespace"),
            ["รักน้ำ", "รักปลา", ""],
        )
        self.assertEqual(
            sent_tokenize("รักน้ำ  รักปลา  ", engine="whitespace+newline"),
            ["รักน้ำ", "รักปลา"],
        )
        self.assertIsNotNone(
            sent_tokenize(
                SENT_1,
                keep_whitespace=False,
                engine="whitespace",
            ),
        )
        self.assertEqual(
            sent_tokenize(SENT_4, engine="whitespace"),
            [["ผม", "กิน", "ข้าว"], ["\n", "เธอ", "เล่น", "เกม"]],
        )
        self.assertNotIn(
            " ",
            sent_tokenize(
                SENT_1,
                engine="whitespace",
                keep_whitespace=False,
            ),
        )
        with self.assertRaises(ValueError):
            sent_tokenize("ฉันไป กิน", engine="XX")  # engine does not exist
        # Reproduce: list with non-string items should return []
        # instead of raising TypeError (str.join raises TypeError, not ValueError)
        self.assertEqual(
            sent_tokenize(["สวัสดี", 123], engine="whitespace+newline"),  # type: ignore[list-item]
            [],
        )
        self.assertEqual(
            sent_tokenize(["สวัสดี", None], engine="whitespace+newline"),  # type: ignore[list-item]
            [],
        )

    def test_subword_tokenize(self):
        self.assertEqual(subword_tokenize(None), [])  # type: ignore[arg-type]
        self.assertEqual(subword_tokenize(""), [])
        self.assertIsInstance(
            subword_tokenize("สวัสดีดาวอังคาร", engine="tcc"), list
        )
        self.assertNotIn("า", subword_tokenize("สวัสดีดาวอังคาร", engine="tcc"))
        self.assertIsInstance(
            subword_tokenize("สวัสดีดาวอังคาร", engine="tcc_p"), list
        )
        self.assertNotIn("า", subword_tokenize("สวัสดีดาวอังคาร", engine="tcc_p"))
        self.assertEqual(subword_tokenize(None, engine="etcc"), [])  # type: ignore[arg-type]
        self.assertEqual(subword_tokenize("", engine="etcc"), [])
        self.assertIsInstance(
            subword_tokenize("สวัสดิีดาวอังคาร", engine="etcc"), list
        )
        self.assertNotIn("า", subword_tokenize("สวัสดีดาวอังคาร", engine="etcc"))
        self.assertIsInstance(subword_tokenize("โควิด19", engine="etcc"), list)
        self.assertNotIn(
            " ", subword_tokenize("พันธมิตร ชา นม", keep_whitespace=False)
        )
        self.assertEqual(
            subword_tokenize("สวัสดีชาวโลก", engine="dict"),
            ["สวัส", "ดี", "ชาว", "โลก"],
        )
        self.assertNotIn("า", subword_tokenize("สวัสดีชาวโลก", engine="dict"))
        self.assertNotIn(
            " ", subword_tokenize("พันธมิตร ชา นม", keep_whitespace=False)
        )
        assert_segment_handles_none_and_empty(self, ssg.segment)
        self.assertEqual(
            subword_tokenize("แมวกินปลา", engine="ssg"),
            ["แมว", "กิน", "ปลา"],
        )
        self.assertIn("ดาว", subword_tokenize("สวัสดีดาวอังคาร", engine="ssg"))
        self.assertNotIn("า", subword_tokenize("สวัสดีดาวอังคาร", engine="ssg"))
        with self.assertRaises(ValueError):
            subword_tokenize("นกแก้ว", engine="XX")  # engine does not exist

    def test_syllable_tokenize(self):
        self.assertIsInstance(syllable_tokenize("โควิด19", engine="dict"), list)
        with self.assertRaises(ValueError):
            syllable_tokenize("นกแก้ว", engine="XX")  # engine does not exist

    def test_word_tokenize(self):
        self.assertEqual(word_tokenize(""), [])
        self.assertEqual(
            word_tokenize("ฉันรักภาษาไทยเพราะฉันเป็นคนไทย"),
            ["ฉัน", "รัก", "ภาษาไทย", "เพราะ", "ฉัน", "เป็น", "คนไทย"],
        )
        self.assertIsNotNone(word_tokenize(TEXT_1, engine="longest"))
        self.assertIsNotNone(word_tokenize(TEXT_1, engine="mm"))
        self.assertIsNotNone(word_tokenize(TEXT_1, engine="newmm"))

        with self.assertRaises(ValueError):
            word_tokenize("หมอนทอง", engine="XX")  # engine does not exist

        self.assertIn(
            "ไฟ", word_tokenize("รถไฟฟ้า", custom_dict=dict_trie(["ไฟ"]))
        )

        with self.assertRaises(NotImplementedError):
            word_tokenize(
                "รถไฟฟ้า", custom_dict=dict_trie(["ไฟ"]), engine="icu"
            )

    def test_etcc(self):
        assert_segment_handles_none_and_empty(self, etcc.segment)
        self.assertIsInstance(etcc.segment("คืนความสุข"), list)
        self.assertEqual(
            etcc.segment("หาเงินเพื่อเรียน"),
            ["หา", "เงิน", "เพื่", "อ", "เรีย", "น"],
        )
        self.assertEqual(etcc.segment("หนังสือ"), ["ห", "นัง", "สือ"])
        self.assertIsNotNone(
            etcc.segment(
                "หมูแมวเหล่านี้ด้วยเหตุผลเชื่อมโยงทางกรรมพันธุ์"
                "สัตว์มีแขนขาหน้าหัวเราะเพราะแข็งขืน"
            )
        )

    def test_longest(self):
        assert_segment_handles_none_and_empty(self, longest.segment)
        self.assertIsInstance(
            longest.segment("กรุงเทพฯมากๆเพราโพาง BKKฯ"), list
        )
        self.assertEqual(
            word_tokenize("ฉันรักภาษาไทยเพราะฉันเป็นคนไทย", engine="longest"),
            ["ฉัน", "รัก", "ภาษาไทย", "เพราะ", "ฉัน", "เป็น", "คนไทย"],
        )
        longest_tokenizer = Tokenizer(["ปวด", "เฉียบ", "พลัน", "เฉียบพลัน"])
        self.assertEqual(
            longest_tokenizer.word_tokenize("ปวดเฉียบพลัน"),
            ["ปวด", "เฉียบพลัน"],
        )
        self.assertEqual(
            longest_tokenizer.word_tokenize("เฉียบพลัน"),
            ["เฉียบพลัน"],
        )
        self.assertEqual(
            longest.segment("ทดสอบ  ทดสอบ  ทดสอบ"),
            ["ทดสอบ", "  ", "ทดสอบ", "  ", "ทดสอบ"],
        )
        self.assertEqual(
            longest.segment("ทดสอบ  ทดสอบ"),
            ["ทดสอบ", "  ", "ทดสอบ"],
        )
        self.assertEqual(
            longest.segment("ทดสอบ    ทดสอบ"),
            ["ทดสอบ", "    ", "ทดสอบ"],
        )

    def test_longest_custom_dict(self):
        """Test switching the custom dict on longest segment function."""
        self.assertEqual(
            word_tokenize("ทดสอบ  ทดสอบ", engine="longest"),
            ["ทดสอบ", "  ", "ทดสอบ"],
        )
        self.assertEqual(
            word_tokenize(
                "ปวดเฉียบพลัน",
                engine="longest",
                custom_dict=dict_trie(["ปวดเฉียบพลัน"]),
            ),
            ["ปวดเฉียบพลัน"],
        )
        self.assertEqual(
            word_tokenize(
                "ทดสอบทดสอบ",
                engine="longest",
                custom_dict=dict_trie(["ทดสอบท"]),
            ),
            ["ทดสอบท", "ดสอบ"],
        )
        self.assertEqual(
            word_tokenize("ทดสอบ  ทดสอบ", engine="longest"),
            ["ทดสอบ", "  ", "ทดสอบ"],
        )

    def test_mm(self):
        assert_segment_handles_none_and_empty(self, multi_cut.segment)
        self.assertIsNotNone(multi_cut.segment("ตัด", dict_trie([""])))

        self.assertEqual(word_tokenize("", engine="mm"), [])
        self.assertEqual(
            word_tokenize("ฉันรักภาษาไทยเพราะฉันเป็นคนไทย", engine="mm"),
            ["ฉัน", "รัก", "ภาษาไทย", "เพราะ", "ฉัน", "เป็น", "คนไทย"],
        )
        self.assertEqual(
            word_tokenize("19...", engine="mm"),
            ["19", "..."],
        )
        self.assertEqual(
            word_tokenize("19.", engine="mm"),
            ["19", "."],
        )
        self.assertEqual(
            word_tokenize("19.84", engine="mm"),
            ["19.84"],
        )
        self.assertEqual(
            word_tokenize("127.0.0.1", engine="mm"),
            ["127.0.0.1"],
        )
        self.assertEqual(
            word_tokenize("USD1,984.42", engine="mm"),
            ["USD", "1,984.42"],
        )

        self.assertIsNotNone(multi_cut.mmcut("ทดสอบ"))

        self.assertIsNotNone(
            multi_cut.find_all_segment("รถไฟฟ้ากรุงเทพมหานครBTS")
        )
        self.assertEqual(multi_cut.find_all_segment(None), [])  # type: ignore[arg-type]

    def test_newmm(self):
        assert_segment_handles_none_and_empty(self, newmm.segment)
        self.assertEqual(
            word_tokenize("ฉันรักภาษาไทยเพราะฉันเป็นคนไทย", engine="newmm"),
            ["ฉัน", "รัก", "ภาษาไทย", "เพราะ", "ฉัน", "เป็น", "คนไทย"],
        )
        self.assertEqual(
            word_tokenize("19...", engine="newmm"),
            ["19", "..."],
        )
        self.assertEqual(
            word_tokenize("19.", engine="newmm"),
            ["19", "."],
        )
        self.assertEqual(
            word_tokenize("19.84", engine="newmm"),
            ["19.84"],
        )
        self.assertEqual(
            word_tokenize("127.0.0.1", engine="newmm"),
            ["127.0.0.1"],
        )
        self.assertEqual(
            word_tokenize("USD1,984.42", engine="newmm"),
            ["USD", "1,984.42"],
        )
        self.assertEqual(
            word_tokenize(
                "สวัสดีครับ สบายดีไหมครับ",
                engine="newmm",
                keep_whitespace=True,
            ),
            ["สวัสดี", "ครับ", " ", "สบายดี", "ไหม", "ครับ"],
        )
        self.assertEqual(
            word_tokenize("จุ๋มง่วงนอนยัง", engine="newmm"),
            ["จุ๋ม", "ง่วงนอน", "ยัง"],
        )
        self.assertEqual(word_tokenize("จุ๋มง่วง", engine="newmm"), ["จุ๋ม", "ง่วง"])
        self.assertEqual(
            word_tokenize("จุ๋ม   ง่วง", engine="newmm", keep_whitespace=False),
            ["จุ๋ม", "ง่วง"],
        )
        self.assertNotIn(
            " ",
            word_tokenize(
                "จุ๋มง่วง",
                keep_whitespace=False,
            ),
        )
        self.assertEqual(
            word_tokenize("(คนไม่เอา)", engine="newmm"),
            ["(", "คน", "ไม่", "เอา", ")"],
        )
        self.assertEqual(
            word_tokenize("กม/ชม", engine="newmm"), ["กม", "/", "ชม"]
        )
        self.assertEqual(
            word_tokenize("สีหน้า(รถ)", engine="newmm"), ["สีหน้า", "(", "รถ", ")"]
        )

    def test_newmm_longtext(self):
        self.assertIsInstance(word_tokenize(LONG_TEXT, engine="newmm"), list)
        self.assertIsInstance(
            word_tokenize(LONG_TEXT, engine="newmm-safe"), list
        )

    def test_newmm_dangertext(self):
        self.assertIsInstance(
            word_tokenize(DANGER_TEXT_1, engine="newmm"), list
        )
        self.assertIsInstance(
            word_tokenize(DANGER_TEXT_2, engine="newmm"), list
        )
        self.assertIsInstance(
            word_tokenize(DANGER_TEXT_3, engine="newmm"), list
        )
        self.assertIsInstance(
            word_tokenize(DANGER_TEXT_1, engine="newmm-safe"), list
        )
        self.assertIsInstance(
            word_tokenize(DANGER_TEXT_2, engine="newmm-safe"), list
        )
        self.assertIsInstance(
            word_tokenize(DANGER_TEXT_3, engine="newmm-safe"), list
        )

    def test_newmm_ambiguous_performance(self):
        # Regression test for issue #893: newmm BFS path explosion.
        # Repeated ambiguous words (e.g. "ด้านหน้า" which can split as
        # "ด้าน"+"หน้า" or stay whole) used to cause exponential BFS blowup.
        # This test verifies that tokenizing 1,000 repetitions completes
        # quickly (well under 1 second).
        text = "ด้านหน้า" * 1000
        t = time.perf_counter()
        result = word_tokenize(text, engine="newmm")
        elapsed = time.perf_counter() - t
        self.assertIsInstance(result, list)
        self.assertGreater(len(result), 0)
        # Should complete in well under 1 second after the BFS fix.
        self.assertLess(elapsed, 5.0)

    def test_newmm_persistent_ambiguity_performance(self):
        # Regression test: the _MAX_GRAPH_SIZE cutoff only limits how many
        # edges are added from a single position in one pass, not the total
        # size the ambiguity graph accumulates across many positions. Text
        # that stays ambiguous for a long stretch (many overlapping
        # dictionary prefixes, e.g. "กรรมกร" repeated) let that graph grow
        # to the size of the whole stretch before the first resolution, and
        # _bfs_shortest_path used to copy the whole path-so-far on every BFS
        # step, making that one resolution O(V x path length). Together this
        # made word_tokenize() quadratic in text length: 48,000 characters
        # of this pattern took over 3 seconds before the fix.
        text = "กรรมกร" * 16000
        t = time.perf_counter()
        result = word_tokenize(text, engine="newmm")
        elapsed = time.perf_counter() - t
        self.assertIsInstance(result, list)
        self.assertGreater(len(result), 0)
        self.assertEqual("".join(result), text)
        self.assertLess(elapsed, 5.0)

    def test_tcc(self):
        assert_segment_handles_none_and_empty(self, tcc.segment)
        self.assertEqual(
            tcc.segment("ประเทศไทย"), ["ป", "ระ", "เท", "ศ", "ไท", "ย"]
        )
        self.assertEqual(tcc.segment("พิสูจน์ได้ค่ะ"), ["พิ", "สูจน์", "ได้", "ค่ะ"])
        self.assertEqual(
            tcc.segment("หอมรดกไทย"), ["ห", "อ", "ม", "ร", "ด", "ก", "ไท", "ย"]
        )
        self.assertEqual(
            tcc.segment("เรือน้อยลอยอยู่"),
            ["เรื", "อ", "น้", "อ", "ย", "ล", "อ", "ย", "อ", "ยู่"],
        )
        self.assertEqual(
            tcc.segment("ประสานงานกับลูกค้า"),
            ["ป", "ระ", "สา", "น", "งา", "น", "กั", "บ", "ลู", "ก", "ค้า"],
        )
        self.assertEqual(
            tcc.segment("ประกันภัยสัมพันธ์"),
            [
                "ป",
                "ระ",
                "กั",
                "น",
                "ภั",
                "ย",
                "สั",
                "ม",
                "พั",
                "นธ์",
            ],  # It don't look like TCC in ETCC paper
        )
        self.assertEqual(tcc.segment("ตากลม"), ["ตา", "ก", "ล", "ม"])
        self.assertEqual(
            tcc.segment("เครื่องมือสื่อสารมีหลายชนิด"),
            [
                "เค",
                "รื่อ",
                "ง",
                "มือ",
                "สื่อ",
                "สา",
                "ร",
                "มี",
                "ห",
                "ลา",
                "ย",
                "ช",
                "นิ",
                "ด",
            ],
        )
        self.assertEqual(tcc.segment("ประชาชน"), ["ป", "ระ", "ชา", "ช", "น"])
        self.assertEqual(tcc.segment("ไหมไทย"), ["ไห", "ม", "ไท", "ย"])
        self.assertEqual(tcc.segment("ยินดี"), ["ยิ", "น", "ดี"])
        self.assertEqual(tcc.segment("ขุดหลุม"), ["ขุ", "ด", "ห", "ลุ", "ม"])
        self.assertEqual(list(tcc.tcc("")), [])
        self.assertEqual(tcc.tcc_pos(""), set())

    def test_tcc_p(self):
        assert_segment_handles_none_and_empty(self, tcc_p.segment)
        self.assertEqual(
            tcc_p.segment("ประเทศไทย"), ["ป", "ระ", "เท", "ศ", "ไท", "ย"]
        )
        self.assertEqual(tcc_p.segment("พิสูจน์ได้ค่ะ"), ["พิ", "สูจน์", "ได้", "ค่ะ"])
        self.assertEqual(
            tcc_p.segment("หอมรดกไทย"),
            ["ห", "อ", "ม", "ร", "ด", "ก", "ไท", "ย"],
        )
        self.assertEqual(
            tcc_p.segment("เรือน้อยลอยอยู่"),
            ["เรือ", "น้", "อ", "ย", "ล", "อ", "ย", "อ", "ยู่"],
        )
        # Not implemented
        # self.assertEqual(
        #     tcc.segment("ประสานงานกับลูกค้า"), ['ป', 'ระ', 'สา', 'น', 'งา', 'น', 'กั', 'บ', 'ลู', 'ก', 'ค้า']
        # )
        # self.assertEqual(
        #     tcc.segment("ประกันภัยสัมพันธ์"), ['ป', 'ระ', 'กั', 'น', 'ภั', 'ย', 'สั', 'ม', 'พั','น','ธ์']
        # )
        # self.assertEqual(
        #     tcc.segment("ตากลม"), ['ตา', 'ก', 'ล', 'ม']
        # )
        self.assertEqual(list(tcc_p.tcc("")), [])
        self.assertEqual(tcc_p.tcc_pos(""), set())
        # tcc_pos_array: edge cases
        self.assertIsInstance(tcc_p.tcc_pos_array(""), bytearray)
        self.assertIsInstance(tcc_p.tcc_pos_array(None), bytearray)  # type: ignore[arg-type]
        self.assertIsInstance(tcc_p.tcc_pos_array(42), bytearray)  # type: ignore[arg-type]
        # valid text: array length must equal len(text)+1 and mark boundaries
        arr = tcc_p.tcc_pos_array("ประเทศ")
        self.assertEqual(len(arr), len("ประเทศ") + 1)
        self.assertEqual(arr[0], 0)  # position 0 is never a boundary

    def test_tcc_p_long_text_scaling(self):
        # tcc_p must scale linearly: matching in place, not on text[p:] copies
        unit = "สวัสดีครับประเทศไทย"

        def best_time(reps: int) -> float:
            text = unit * reps
            best = float("inf")
            for _ in range(3):
                start = time.perf_counter()
                arr = tcc_p.tcc_pos_array(text)
                best = min(best, time.perf_counter() - start)
            self.assertEqual(len(arr), len(text) + 1)
            self.assertEqual("".join(tcc_p.tcc(text)), text)
            return best

        small = best_time(10000)
        large = best_time(40000)
        # 4x the text: about 4x the time if linear, about 16x if quadratic
        self.assertLess(large, max(small, 0.01) * 10)

    def test_display_cell_tokenize(self):
        self.assertEqual(display_cell_tokenize(""), [])
        self.assertEqual(
            display_cell_tokenize("แม่น้ำอยู่ที่ไหน"),
            ["แ", "ม่", "น้ํ", "า", "อ", "ยู่", "ที่", "ไ", "ห", "น"],
        )
        self.assertEqual(display_cell_tokenize("สวัสดี"), ["ส", "วั", "ส", "ดี"])
        self.assertEqual(
            display_cell_tokenize("ทดสอบ"), ["ท", "ด", "ส", "อ", "บ"]
        )
        self.assertEqual(
            display_cell_tokenize("ภาษาไทย"),
            ["ภ", "า", "ษ", "า", "ไ", "ท", "ย"],
        )

    def test_paragraph_tokenize(self):
        # Test error handling for invalid engine
        text = "(1) บทความนี้ผู้เขียนสังเคราะห์ขึ้นมาจากผลงานวิจัยที่เคยทำมาในอดีต"
        with self.assertRaises(ValueError):
            paragraph_tokenize(text, engine="non-existent-engine")

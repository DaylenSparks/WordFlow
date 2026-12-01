"""蒸馏英语 850 词离线词典。音标采用英式宽式 IPA，例句对应首义。

有强弱读或词性异读时列出常见读音。首义用于计划中的单次出现，
其余义项供词头详情查阅。
"""

BASIC850_LEXICON = {
    # 操作与功能词
    "come": {
        "phonetic": "kʌm",
        "senses": [
            ("v", "来；向说话人或约定地点移动", "Move towards the speaker or a meeting place."),
        ],
        "example": "Can you come over after work?",
    },
    "get": {
        "phonetic": "ɡet",
        "senses": [
            ("v", "得到、取得；设法弄到所需的东西", "Obtain or receive something."),
            ("v", "变得；后接形容词表示状态变化", "Become different in some way."),
        ],
        "example": "Where can I get a spare key?",
    },
    "give": {
        "phonetic": "ɡɪv",
        "senses": [
            ("v", "给、交给；把东西递给某人", "Hand something to another person."),
        ],
        "example": "Please give the driver your ticket.",
    },
    "go": {
        "phonetic": "ɡəʊ",
        "senses": [
            ("v", "去、前往；从此处移向别处", "Travel from here to another place."),
        ],
        "example": "Shall we go by train?",
    },
    "keep": {
        "phonetic": "kiːp",
        "senses": [
            ("v", "保留；让某物继续处于某种状态", "Hold on to something or maintain its condition."),
        ],
        "example": "Keep the receipt in case the jacket doesn't fit.",
    },
    "let": {
        "phonetic": "let",
        "senses": [
            ("v", "允许；让某人做某事，后接动词原形", "Allow someone to do something."),
        ],
        "example": "Let me carry that bag for you.",
    },
    "make": {
        "phonetic": "meɪk",
        "senses": [
            ("v", "制作、做成；把材料加工成成品", "Create something from parts or ingredients."),
            ("v", "使、让；促使某人做某事或改变状态", "Cause someone or something to change."),
        ],
        "example": "We can make soup with the leftover vegetables.",
    },
    "put": {
        "phonetic": "pʊt",
        "senses": [
            ("v", "放置；使物品处于指定位置", "Place something in a particular position."),
        ],
        "example": "Put the lid back on the jar.",
    },
    "seem": {
        "phonetic": "siːm",
        "senses": [
            ("v", "似乎、好像；描述观察所得的印象", "Give the impression of being a certain way."),
        ],
        "example": "These shoes seem a little tight.",
    },
    "take": {
        "phonetic": "teɪk",
        "senses": [
            ("v", "拿走、带去；将人或物带往另一处", "Carry someone or something to another place."),
            ("v", "需要、花费（时间）", "Require a certain amount of time."),
        ],
        "example": "Take an umbrella when you leave.",
    },
    "be": {
        "phonetic": "biː, bi",
        "senses": [
            ("v", "是；处于某种状态，连接主语与身份或描述", "Link a subject to its identity or condition."),
            ("v", "构成进行时或被动语态的助动词", "Combine with a participle to mark continuous aspect or passive voice."),
        ],
        "example": "The office should be quiet by noon.",
    },
    "do": {
        "phonetic": "duː, də",
        "senses": [
            ("v", "做、处理；完成任务或活动", "Perform a task or activity."),
            ("v", "构成一般疑问句、否定句或强调的助动词", "Form questions and negatives or add emphasis."),
        ],
        "example": "Can you do the washing-up tonight?",
    },
    "have": {
        "phonetic": "hæv, həv",
        "senses": [
            ("v", "有、拥有；表示关系或具备的条件", "Possess something or stand in a relationship."),
            ("v", "与过去分词连用构成完成时", "Combine with a past participle to form a perfect tense."),
        ],
        "example": "We have two spare seats in the car.",
    },
    "say": {
        "phonetic": "seɪ",
        "senses": [
            ("v", "说出；用语言表达内容或引述原话", "Put a thought into words."),
        ],
        "example": "What did she say about the move?",
    },
    "see": {
        "phonetic": "siː",
        "senses": [
            ("v", "看见；用眼睛辨认出人或事物", "Notice something with your eyes."),
            ("v", "明白；理解某人的意思", "Understand a point or explanation."),
        ],
        "example": "You can see the sea from this window.",
    },
    "send": {
        "phonetic": "send",
        "senses": [
            ("v", "寄送、发送；安排物品或信息送达", "Arrange for something to reach a recipient."),
        ],
        "example": "I'll send the address by email.",
    },
    "may": {
        "phonetic": "meɪ",
        "senses": [
            ("v", "可能、也许；表示尚不确定的情况", "Mark a possibility that remains open."),
            ("v", "可以；用于正式请求或给予许可", "Ask for or grant permission formally."),
        ],
        "example": "The parcel may arrive before lunch.",
    },
    "will": {
        "phonetic": "wɪl, wəl",
        "senses": [
            ("v", "将、会；表达预测、承诺或临时决定", "Express a prediction or commitment."),
            ("n", "意志；坚持做某事的决心", "The determination to act despite difficulty."),
        ],
        "example": "I'll call when I arrive, and Tom will meet me.",
    },
    "about": {
        "phonetic": "əˈbaʊt",
        "senses": [
            ("prep", "关于；引出谈话、书籍等涉及的主题", "Introduce the subject of a discussion."),
            ("adv", "大约；表示数值是估计值", "Indicate an approximate amount."),
        ],
        "example": "We talked about the change in rent.",
    },
    "across": {
        "phonetic": "əˈkrɒs",
        "senses": [
            ("prep", "横过；从某个空间的一边到另一边", "From one side of something to the other."),
        ],
        "example": "We walked across the bridge.",
    },
    "after": {
        "phonetic": "ˈɑːftə",
        "senses": [
            ("prep", "在某事之后；表示时间上的先后", "Later than a specified event or time."),
            ("conj", "在……之后；引出先发生的动作", "Introduce an event that happens first."),
        ],
        "example": "Let's meet after the concert.",
    },
    "against": {
        "phonetic": "əˈɡenst",
        "senses": [
            ("prep", "倚着、紧靠；与某物接触并受到支撑", "Touching a surface for support."),
            ("prep", "反对；与某人或某事相抗衡", "In opposition to a person or proposal."),
        ],
        "example": "Lean the ladder against the wall.",
    },
    "among": {
        "phonetic": "əˈmʌŋ",
        "senses": [
            ("prep", "在……之中；处于一群人或事物中间", "In the midst of a group."),
        ],
        "example": "She found the letter among some old photos.",
    },
    "at": {
        "phonetic": "ət, æt",
        "senses": [
            ("prep", "在某处或某时；标明具体地点或时刻", "Identify a particular point in space or time."),
        ],
        "example": "Meet me at the entrance at six.",
    },
    "before": {
        "phonetic": "bɪˈfɔː",
        "senses": [
            ("prep", "在……之前；早于指定时刻或事件", "Earlier than a particular time or event."),
            ("conj", "在……以前；引出稍后发生的动作", "Introduce an event that happens later."),
        ],
        "example": "We need an answer before Friday.",
    },
    "between": {
        "phonetic": "bɪˈtwiːn",
        "senses": [
            ("prep", "在……之间；指出两端或各方的关系", "In the space separating distinct points or people."),
        ],
        "example": "There's a bench between the two trees.",
    },
    "by": {
        "phonetic": "baɪ",
        "senses": [
            ("prep", "在……旁边；靠近某地或某人", "Beside or close to something."),
            ("prep", "不迟于；指出截止时间", "No later than a specified time."),
            ("prep", "由；引出动作的执行者", "Identify the agent of a passive verb."),
        ],
        "example": "Leave the parcel by the door.",
    },
    "down": {
        "phonetic": "daʊn",
        "senses": [
            ("adv", "向下；朝较低的位置或楼层", "Towards a lower position."),
            ("prep", "沿着……向下或向前", "Along a slope, road, or passage."),
        ],
        "example": "The lift is going down.",
    },
    "from": {
        "phonetic": "frəm, frɒm",
        "senses": [
            ("prep", "从、来自；标明动作的起点或事物的来源", "Identify a starting point or source."),
        ],
        "example": "The last bus from town leaves at ten.",
    },
    "in": {
        "phonetic": "ɪn",
        "senses": [
            ("prep", "在……里；位于空间或范围之内", "Inside a place or within its boundaries."),
            ("adv", "在家、在场；进入室内", "Inside or present at a place."),
        ],
        "example": "Your charger is in the top drawer.",
    },
    "off": {
        "phonetic": "ɒf",
        "senses": [
            ("adv", "关掉、断开；停止运转或供电", "Disconnected or no longer operating."),
            ("prep", "从……离开；脱离某个表面", "Away from a surface or position."),
        ],
        "example": "Switch the lamp off before bed.",
    },
    "on": {
        "phonetic": "ɒn",
        "senses": [
            ("prep", "在……上；接触某物的表面", "In contact with a supporting surface."),
            ("adv", "开着；设备处于工作状态", "Operating or receiving power."),
        ],
        "example": "I left my glasses on the shelf.",
    },
    "over": {
        "phonetic": "ˈəʊvə",
        "senses": [
            ("prep", "在……上方；越过或横跨某处", "Above or across something."),
            ("adv", "结束；指事情已经完结", "Finished or at an end."),
        ],
        "example": "A cable runs over the road.",
    },
    "through": {
        "phonetic": "θruː",
        "senses": [
            ("prep", "穿过；从内部经过直至另一端", "From one end to another via the inside."),
        ],
        "example": "The path runs through a pine forest.",
    },
    "to": {
        "phonetic": "tə, tuː",
        "senses": [
            ("prep", "向、到；指明目的地或接收者", "Mark a destination or recipient."),
            ("part", "与动词原形连用构成不定式", "Introduce the base form of an infinitive."),
        ],
        "example": "Could you take this to reception?",
    },
    "under": {
        "phonetic": "ˈʌndə",
        "senses": [
            ("prep", "在……下面；位于较低且常被覆盖的位置", "Below something or beneath its surface."),
        ],
        "example": "The cat hid under the sofa.",
    },
    "up": {
        "phonetic": "ʌp",
        "senses": [
            ("adv", "向上；到较高的位置", "Towards a higher position."),
            ("prep", "沿着……向上", "Along a route towards a higher point."),
        ],
        "example": "Pull the handle up to unlock the seat.",
    },
    "with": {
        "phonetic": "wɪð",
        "senses": [
            ("prep", "和……一起；伴随或与他人共同做事", "In the company of another person."),
            ("prep", "用、凭借；引出所用工具", "Identify the instrument used."),
        ],
        "example": "I'm travelling with my sister.",
    },
    "as": {
        "phonetic": "əz, æz",
        "senses": [
            ("prep", "作为；以某种身份或用途", "In the role or capacity of something."),
            ("conj", "当……时；引出同时发生的事情", "Introduce an event happening at the same time."),
        ],
        "example": "She works as a guide.",
    },
    "for": {
        "phonetic": "fə, fɔː",
        "senses": [
            ("prep", "给、为了；指出受益者或用途", "Identify the intended recipient or purpose."),
            ("prep", "持续；引出一段时间", "Indicate how long something lasts."),
        ],
        "example": "I saved a seat for you.",
    },
    "of": {
        "phonetic": "əv, ɒv",
        "senses": [
            ("prep", "……的；连接整体与部分或事物与其所属者", "Link a part or feature to its whole."),
        ],
        "example": "The handle of my mug has cracked.",
    },
    "till": {
        "phonetic": "tɪl",
        "senses": [
            ("prep", "直到；表示动作或状态持续的终点", "Up to a particular time."),
            ("n", "收银台；商店里收款的设备", "The machine or station where customers pay."),
        ],
        "example": "We're open till nine tonight.",
    },
    "than": {
        "phonetic": "ðən, ðæn",
        "senses": [
            ("conj", "比；在比较级之后引出比较对象", "Introduce the other side of a comparison."),
        ],
        "example": "It took longer than we expected.",
    },
    "a": {
        "phonetic": "ə, eɪ",
        "senses": [
            ("art", "一个；用于辅音音素前，泛指单数可数事物", "Introduce one nonspecific countable item before a consonant sound."),
        ],
        "example": "Could I borrow a pen?",
    },
    "the": {
        "phonetic": "ðə, ði, ðiː",
        "senses": [
            ("art", "这、那；特指双方知道或语境中可确定的事物", "Mark a noun as identifiable to the listener."),
        ],
        "example": "Please close the window by your desk.",
    },
    "all": {
        "phonetic": "ɔːl",
        "senses": [
            ("det", "所有的；表示所指群体或数量的全部", "Include every member or the whole amount."),
            ("pron", "全部；所指的所有人或事物", "Refer to everyone or everything mentioned."),
        ],
        "example": "All passengers must show a ticket.",
    },
    "any": {
        "phonetic": "ˈeni",
        "senses": [
            ("det", "一些、任何；常用于疑问句或否定句", "Refer to an unspecified quantity or member."),
        ],
        "example": "Do you have any spare batteries?",
    },
    "every": {
        "phonetic": "ˈevri",
        "senses": [
            ("det", "每一个；逐一涵盖某组成员，后接单数名词", "Include each member of a group individually."),
        ],
        "example": "Every seat has a reading light.",
    },
    "little": {
        "phonetic": "ˈlɪtəl",
        "senses": [
            ("adj", "小的；形容尺寸小或年纪小", "Small in size or young in age."),
            ("det", "几乎没有；修饰不可数名词", "Indicate a small, often insufficient amount."),
        ],
        "example": "Our little dog sleeps by the fire.",
    },
    "much": {
        "phonetic": "mʌtʃ",
        "senses": [
            ("det", "许多、大量；与不可数名词连用", "Refer to a large amount of something uncountable."),
            ("adv", "很大程度上；常修饰比较级", "Indicate a considerable degree of difference."),
        ],
        "example": "There isn't much milk left.",
    },
    "no": {
        "phonetic": "nəʊ",
        "senses": [
            ("det", "没有任何；表示数量为零", "Indicate the absence of something."),
            ("int", "不；用于否定回答或拒绝", "Give a negative reply."),
        ],
        "example": "There are no seats left on this train.",
    },
    "other": {
        "phonetic": "ˈʌðə",
        "senses": [
            ("adj", "其他的；指有别于已提到的对象", "Different from the one already mentioned."),
        ],
        "example": "Try the other entrance on King Street.",
    },
    "some": {
        "phonetic": "sʌm",
        "senses": [
            ("det", "一些；指未说明的数量或数目", "Refer to an unspecified amount or number."),
        ],
        "example": "We need some fresh towels.",
    },
    "such": {
        "phonetic": "sʌtʃ",
        "senses": [
            ("det", "这样的；指具有所说类型或程度的事物", "Refer to a particular kind or degree."),
        ],
        "example": "I've never seen such clear water.",
    },
    "that": {
        "phonetic": "ðæt",
        "senses": [
            ("det", "那个；指较远或前文提到的对象", "Point out a more distant or previously mentioned thing."),
            ("conj", "引出陈述性从句", "Introduce a clause reporting a fact or thought."),
        ],
        "example": "Could you pass me that red folder?",
    },
    "this": {
        "phonetic": "ðɪs",
        "senses": [
            ("det", "这个；指近处或当前正在谈论的对象", "Identify something nearby or currently relevant."),
        ],
        "example": "Does this bus stop at the museum?",
    },
    "i": {
        "phonetic": "aɪ",
        "senses": [
            ("pron", "我；第一人称单数主格，书写时始终大写", "Refer to the speaker as the subject of a verb."),
        ],
        "example": "I usually walk to work.",
    },
    "he": {
        "phonetic": "hiː",
        "senses": [
            ("pron", "他；用作主语，指已知的男性或男孩", "Refer to a male person as the subject."),
        ],
        "example": "Ben said he would bring dessert.",
    },
    "you": {
        "phonetic": "juː",
        "senses": [
            ("pron", "你、你们；称呼听者，可作主语或宾语", "Address one or more listeners directly."),
        ],
        "example": "I'll save you a seat.",
    },
    "who": {
        "phonetic": "huː",
        "senses": [
            ("pron", "谁；询问身份或引出描述人的定语从句", "Ask about a person or introduce a clause describing one."),
        ],
        "example": "Who left these keys on my desk?",
    },
    "and": {
        "phonetic": "ənd, ænd",
        "senses": [
            ("conj", "和、并且；连接同类成分或连续动作", "Join items or actions in a sequence."),
        ],
        "example": "Bring your passport and a recent photo.",
    },
    "because": {
        "phonetic": "bɪˈkɒz",
        "senses": [
            ("conj", "因为；引出原因或解释", "Introduce the reason for something."),
        ],
        "example": "We walked because the buses had stopped.",
    },
    "but": {
        "phonetic": "bət, bʌt",
        "senses": [
            ("conj", "但是；连接意义转折的成分或分句", "Introduce a contrasting idea."),
        ],
        "example": "The room is small but bright.",
    },
    "or": {
        "phonetic": "ɔː",
        "senses": [
            ("conj", "或者；引出另一种选择", "Introduce an alternative."),
        ],
        "example": "Would you prefer tea or coffee?",
    },
    "if": {
        "phonetic": "ɪf",
        "senses": [
            ("conj", "如果；引出事情成立的条件", "Introduce a condition for something to happen."),
        ],
        "example": "Call me if the gate is locked.",
    },
    "though": {
        "phonetic": "ðəʊ",
        "senses": [
            ("conj", "虽然；引出与主句形成让步关系的情况", "Introduce a fact that contrasts with the main point."),
        ],
        "example": "Though it was late, the cafe was still busy.",
    },
    "while": {
        "phonetic": "waɪl",
        "senses": [
            ("conj", "在……期间；连接同时发生的动作", "Introduce an action happening at the same time."),
            ("n", "一段时间；常见于 for a while", "A limited period of time."),
        ],
        "example": "I'll chop the onions while you heat the pan.",
    },
    "how": {
        "phonetic": "haʊ",
        "senses": [
            ("adv", "怎样；询问方式、情况或程度", "Ask about manner, condition, or degree."),
        ],
        "example": "How did you fix the leak?",
    },
    "when": {
        "phonetic": "wen",
        "senses": [
            ("adv", "何时；询问事情发生的时间", "Ask at what time an event happens."),
            ("conj", "当……时；引出时间从句", "Introduce the time of an event."),
        ],
        "example": "When does the next train leave?",
    },
    "where": {
        "phonetic": "weə",
        "senses": [
            ("adv", "在哪里；询问地点或去向", "Ask about a location or destination."),
        ],
        "example": "Where did you park the car?",
    },
    "why": {
        "phonetic": "waɪ",
        "senses": [
            ("adv", "为什么；询问某事的原因", "Ask for the reason behind something."),
        ],
        "example": "Why is the shop closed today?",
    },
    "again": {
        "phonetic": "əˈɡen",
        "senses": [
            ("adv", "再一次；重复先前的动作或状态", "Once more after a previous occasion."),
        ],
        "example": "Could you read the address again?",
    },
    "ever": {
        "phonetic": "ˈevə",
        "senses": [
            ("adv", "在任何时候；常见于询问经历的问句", "At any time, often in questions about experience."),
        ],
        "example": "Have you ever missed the last train?",
    },
    "far": {
        "phonetic": "fɑː",
        "senses": [
            ("adv", "远；相隔很长的距离", "At or over a considerable distance."),
        ],
        "example": "How far is the station from here?",
    },
    "forward": {
        "phonetic": "ˈfɔːwəd",
        "senses": [
            ("adv", "向前；朝面对的方向移动", "Towards the direction one is facing."),
        ],
        "example": "Step forward when you hear your name.",
    },
    "here": {
        "phonetic": "hɪə",
        "senses": [
            ("adv", "在这里；指说话人所在或指定的位置", "At the speaker's location."),
        ],
        "example": "You can leave your coat here.",
    },
    "near": {
        "phonetic": "nɪə",
        "senses": [
            ("prep", "靠近；与某地相距不远", "A short distance from something."),
        ],
        "example": "We found a quiet cafe near the station.",
    },
    "now": {
        "phonetic": "naʊ",
        "senses": [
            ("adv", "现在；在目前这个时刻", "At the present moment."),
        ],
        "example": "We should leave now to beat the traffic.",
    },
    "out": {
        "phonetic": "aʊt",
        "senses": [
            ("adv", "在外面；离开室内或原来的位置", "Outside or away from an enclosed place."),
        ],
        "example": "Let's eat out tonight.",
    },
    "still": {
        "phonetic": "stɪl",
        "senses": [
            ("adv", "仍然；表示情况持续至今", "Indicate that a situation continues."),
            ("adj", "静止的；没有移动的", "Remaining in one position without moving."),
        ],
        "example": "The bread is still warm.",
    },
    "then": {
        "phonetic": "ðen",
        "senses": [
            ("adv", "然后；在所说的那个时候", "Next in sequence or at that time."),
        ],
        "example": "Fold the paper, then cut along the line.",
    },
    "there": {
        "phonetic": "ðeə",
        "senses": [
            ("adv", "在那里；指离说话人较远的地方", "At a place away from the speaker."),
        ],
        "example": "Leave the boxes over there.",
    },
    "together": {
        "phonetic": "təˈɡeðə",
        "senses": [
            ("adv", "一起；共同参与或处于同一处", "With one another or in the same place."),
        ],
        "example": "We cooked dinner together.",
    },
    "well": {
        "phonetic": "wel",
        "senses": [
            ("adv", "好好地；以熟练或令人满意的方式", "In a skilled or satisfactory way."),
            ("adj", "健康的；身体状况良好", "In good health."),
        ],
        "example": "These gloves fit well.",
    },
    "almost": {
        "phonetic": "ˈɔːlməʊst",
        "senses": [
            ("adv", "几乎；十分接近但尚未达到", "Very nearly, but not completely."),
        ],
        "example": "The kettle is almost empty.",
    },
    "enough": {
        "phonetic": "ɪˈnʌf",
        "senses": [
            ("det", "足够的；达到某种需要的数量", "As much or as many as needed."),
            ("adv", "足够地；置于形容词或副词之后", "To the required degree."),
        ],
        "example": "Is there enough rice for three?",
    },
    "even": {
        "phonetic": "ˈiːvən",
        "senses": [
            ("adv", "甚至；强调出乎意料的情况", "Emphasize something surprising or extreme."),
            ("adj", "平坦的；表面高度一致的", "Flat and level across a surface."),
        ],
        "example": "Even the dog refused to go outside.",
    },
    "not": {
        "phonetic": "nɒt",
        "senses": [
            ("adv", "不、没有；否定动作、状态或判断", "Make a verb or statement negative."),
        ],
        "example": "The back door is not locked.",
    },
    "only": {
        "phonetic": "ˈəʊnli",
        "senses": [
            ("adv", "仅仅；把数量或范围限制在所说对象之内", "Restrict the scope or amount of something."),
        ],
        "example": "We only need one more chair.",
    },
    "quite": {
        "phonetic": "kwaɪt",
        "senses": [
            ("adv", "相当；表示程度较高，有时表示完全", "Indicate a considerable or complete degree."),
        ],
        "example": "The kitchen gets quite warm in summer.",
    },
    "so": {
        "phonetic": "səʊ",
        "senses": [
            ("adv", "这么、如此；强调性质或程度", "Indicate the degree of a quality."),
            ("conj", "因此；引出前述情况的结果", "Introduce a result or consequence."),
        ],
        "example": "Why is the water so cold?",
    },
    "very": {
        "phonetic": "ˈveri",
        "senses": [
            ("adv", "非常；加强形容词或副词的程度", "Intensify a gradable adjective or adverb."),
        ],
        "example": "The instructions were very clear.",
    },
    "tomorrow": {
        "phonetic": "təˈmɒrəʊ",
        "senses": [
            ("adv", "明天；在今天之后的第一天", "On the day following today."),
        ],
        "example": "Can we finish this tomorrow?",
    },
    "yesterday": {
        "phonetic": "ˈjestədeɪ",
        "senses": [
            ("adv", "昨天；在今天之前的那一天", "On the day before today."),
        ],
        "example": "The replacement part arrived yesterday.",
    },
    "north": {
        "phonetic": "nɔːθ",
        "senses": [
            ("n", "北方；地图上通常位于上方的方位", "The direction opposite south."),
        ],
        "example": "Cold air is moving in from the north.",
    },
    "south": {
        "phonetic": "saʊθ",
        "senses": [
            ("n", "南方；与北相对的地理方位", "The compass direction opposite north."),
            ("adv", "向南；朝南方", "Towards the south."),
        ],
        "example": "The south of the island gets more sunshine.",
    },
    "east": {
        "phonetic": "iːst",
        "senses": [
            ("n", "东方；太阳升起的大致方向", "The direction from which the sun rises."),
        ],
        "example": "The sky in the east was turning pink.",
    },
    "west": {
        "phonetic": "west",
        "senses": [
            ("n", "西方；太阳落下的大致方向", "The direction in which the sun sets."),
        ],
        "example": "The storm came from the west.",
    },
    "please": {
        "phonetic": "pliːz",
        "senses": [
            ("adv", "请；使请求或邀请更礼貌", "Soften a request or invitation."),
            ("v", "使高兴；使满意", "Give someone pleasure or satisfaction."),
        ],
        "example": "Please leave your shoes by the door.",
    },
    "yes": {
        "phonetic": "jes",
        "senses": [
            ("int", "是的；用于肯定回答或表示同意", "Give an affirmative answer or express agreement."),
        ],
        "example": "She said yes before I finished asking.",
    },
    # 常用事物与概念
    "account": {
        "phonetic": "əˈkaʊnt",
        "senses": [
            ("n", "账户；银行或网站为用户保存资料和交易的记录", "A record of a customer's funds or activity."),
            ("n", "叙述；对所发生事情的说明", "A description of what happened."),
            ("v", "解释；account for 表示说明原因或占比", "Explain a cause or make up a proportion."),
        ],
        "example": "My salary goes straight into my account.",
    },
    "act": {
        "phonetic": "ækt",
        "senses": [
            ("n", "行为、举动；某人有意做的一件事", "A single deliberate deed."),
            ("v", "行动；采取措施或扮演角色", "Take action or perform a role."),
        ],
        "example": "That small act of kindness made my day.",
    },
    "addition": {
        "phonetic": "əˈdɪʃən",
        "senses": [
            ("n", "新增部分；给原有事物增添的人或物", "Something newly added to what already exists."),
            ("n", "加法；把数值相加的运算", "The operation of adding numbers."),
        ],
        "example": "The balcony is a welcome addition to the flat.",
    },
    "adjustment": {
        "phonetic": "əˈdʒʌstmənt",
        "senses": [
            ("n", "调整；为改善效果而做的小幅改动", "A small change made to improve a fit or result."),
        ],
        "example": "The brakes need a slight adjustment.",
    },
    "advertisement": {
        "phonetic": "ədˈvɜːtɪsmənt",
        "senses": [
            ("n", "广告；向公众推介产品、服务或职位的信息", "A public message promoting goods, services, or a vacancy."),
        ],
        "example": "I saw an advertisement for a part-time cook.",
    },
    "agreement": {
        "phonetic": "əˈɡriːmənt",
        "senses": [
            ("n", "协议；各方商定的安排或共同意见", "An arrangement accepted by the parties involved."),
        ],
        "example": "We reached an agreement on the rent.",
    },
    "air": {
        "phonetic": "eə",
        "senses": [
            ("n", "空气；包围地球、供呼吸的气体混合物", "The mixture of gases that we breathe."),
            ("v", "通风；使衣物或房间接触新鲜空气", "Expose something to fresh air."),
        ],
        "example": "Open the window and let some fresh air in.",
    },
    "amount": {
        "phonetic": "əˈmaʊnt",
        "senses": [
            ("n", "数量、总量；常用于不可数的事物", "A quantity, especially of something uncountable."),
        ],
        "example": "Use a small amount of oil.",
    },
    "amusement": {
        "phonetic": "əˈmjuːzmənt",
        "senses": [
            ("n", "觉得有趣的心情；消遣带来的乐趣", "The enjoyment of something funny or entertaining."),
        ],
        "example": "She watched the kittens with amusement.",
    },
    "animal": {
        "phonetic": "ˈænɪməl",
        "senses": [
            ("n", "动物；靠摄取食物生存的生物，如鸟兽鱼虫", "A living creature such as a bird, fish, or mammal."),
        ],
        "example": "What kind of animal made these tracks?",
    },
    "answer": {
        "phonetic": "ˈɑːnsə",
        "senses": [
            ("n", "回答；针对问题给出的解释或解答", "A reply to a question or a solution to a problem."),
            ("v", "回答；接听电话或应门", "Respond to a question, call, or knock."),
        ],
        "example": "I couldn't find the answer in the manual.",
    },
    "apparatus": {
        "phonetic": "ˌæpəˈreɪtəs",
        "senses": [
            ("n", "成套设备；为某项实验或作业配备的器材", "Equipment assembled for a particular purpose."),
        ],
        "example": "Check the breathing apparatus before the dive.",
    },
    "approval": {
        "phonetic": "əˈpruːvəl",
        "senses": [
            ("n", "批准、认可；正式同意某项计划或行动", "Permission or a favourable judgement."),
        ],
        "example": "The repairs need the owner's approval.",
    },
    "argument": {
        "phonetic": "ˈɑːɡjəmənt",
        "senses": [
            ("n", "争论、口角；双方意见相左的交锋", "A disagreement expressed in words."),
            ("n", "论据；支持观点的一组理由", "Reasons offered in support of a claim."),
        ],
        "example": "We had an argument about the bill.",
    },
    "art": {
        "phonetic": "ɑːt",
        "senses": [
            ("n", "艺术；以绘画、雕塑等形式表达想法的创作", "Creative work expressing ideas through form or imagery."),
        ],
        "example": "The gallery displays art by local students.",
    },
    "attack": {
        "phonetic": "əˈtæk",
        "senses": [
            ("n", "袭击、攻击；为造成伤害而采取的行动", "An aggressive action intended to cause harm."),
            ("v", "攻击；猛烈批评", "Try to harm or strongly criticize."),
        ],
        "example": "The fence kept the sheep safe from attack.",
    },
    "attempt": {
        "phonetic": "əˈtempt",
        "senses": [
            ("n", "尝试；为实现某个目标而作的努力", "An effort to achieve a particular result."),
            ("v", "试图；努力去做", "Try to do or achieve something."),
        ],
        "example": "My first attempt at baking bread went well.",
    },
    "attention": {
        "phonetic": "əˈtenʃən",
        "senses": [
            ("n", "注意力；把思绪集中在某人或某事上", "Mental focus directed towards something."),
        ],
        "example": "The unusual sound caught my attention.",
    },
    "attraction": {
        "phonetic": "əˈtrækʃən",
        "senses": [
            ("n", "吸引人的事物；值得游览的景点", "A feature or place that draws visitors."),
            ("n", "吸引力；对某人的好感", "A feeling of being drawn towards someone."),
        ],
        "example": "The lighthouse is the island's main attraction.",
    },
    "authority": {
        "phonetic": "ɔːˈθɒrəti",
        "senses": [
            ("n", "职权；作出决定或发出指令的权力", "The power to make decisions or give orders."),
            ("n", "主管机构；管理某类事务的机关", "An official body responsible for an area."),
        ],
        "example": "Only the manager has the authority to approve refunds.",
    },
    "back": {
        "phonetic": "bæk",
        "senses": [
            ("n", "背部；身体从肩到腰的后侧", "The rear part of the body below the neck."),
            ("adv", "回到原处；向后", "Towards an earlier place or position."),
            ("v", "支持；提供援助或资金", "Give someone support or funding."),
        ],
        "example": "My back aches after long drives.",
    },
    "balance": {
        "phonetic": "ˈbæləns",
        "senses": [
            ("n", "平衡；保持稳定而不倾倒的状态", "The ability to stay steady without falling."),
            ("n", "余额；账户里剩下的钱", "Money remaining in an account."),
            ("v", "使平衡；稳稳放置", "Keep something steady."),
        ],
        "example": "Hold the rail if you lose your balance.",
    },
    "base": {
        "phonetic": "beɪs",
        "senses": [
            ("n", "底座、基部；承托上方结构的部分", "The lower part supporting a structure."),
            ("v", "以……为基础；常与 on 连用", "Use something as the foundation for an idea."),
        ],
        "example": "Water collected around the base of the statue.",
    },
    "behaviour": {
        "phonetic": "bɪˈheɪvjə",
        "senses": [
            ("n", "行为举止；人在特定情境中的表现", "The way a person or animal acts."),
        ],
        "example": "The trainer noticed a change in the dog's behaviour.",
    },
    "belief": {
        "phonetic": "bɪˈliːf",
        "senses": [
            ("n", "信念；相信某事为真的看法", "A conviction that something is true."),
        ],
        "example": "Travel challenged my belief that everyone ate dinner early.",
    },
    "birth": {
        "phonetic": "bɜːθ",
        "senses": [
            ("n", "出生、分娩；新生命来到世上的过程", "The event of a baby being born."),
        ],
        "example": "Please enter your date of birth.",
    },
    "bit": {
        "phonetic": "bɪt",
        "senses": [
            ("n", "小块、少量；从整体中分出的一点", "A small piece or amount of something."),
        ],
        "example": "There's a bit of bread left.",
    },
    "bite": {
        "phonetic": "baɪt",
        "senses": [
            ("n", "咬下的一口；一次用牙齿咬合的动作", "An act of cutting into food with the teeth."),
            ("v", "咬；用牙齿夹住或切断", "Grip or cut with the teeth."),
        ],
        "example": "Take a bite and tell me what you think.",
    },
    "blood": {
        "phonetic": "blʌd",
        "senses": [
            ("n", "血液；在体内循环并输送氧气的液体", "The fluid carrying oxygen around the body."),
        ],
        "example": "The nurse took a small blood sample.",
    },
    "blow": {
        "phonetic": "bləʊ",
        "senses": [
            ("n", "重击；打击造成的冲击或挫折", "A forceful hit or a damaging setback."),
            ("v", "吹；使空气流动", "Move air or be carried by wind."),
        ],
        "example": "Losing the contract was a heavy blow.",
    },
    "body": {
        "phonetic": "ˈbɒdi",
        "senses": [
            ("n", "身体；人或动物的整个躯体", "The physical form of a person or animal."),
        ],
        "example": "Give your body time to recover.",
    },
    "brass": {
        "phonetic": "brɑːs",
        "senses": [
            ("n", "黄铜；由铜和锌制成的黄色合金", "A yellow alloy made from copper and zinc."),
        ],
        "example": "The old door has a brass handle.",
    },
    "bread": {
        "phonetic": "bred",
        "senses": [
            ("n", "面包；用面粉和水等制成的主食", "Food made by baking a dough of flour and water."),
        ],
        "example": "We bought fresh bread on the way home.",
    },
    "breath": {
        "phonetic": "breθ",
        "senses": [
            ("n", "呼吸的一口气；吸入或呼出的空气", "Air taken in or let out in a single cycle."),
        ],
        "example": "Take a slow breath before you speak.",
    },
    "brother": {
        "phonetic": "ˈbrʌðə",
        "senses": [
            ("n", "兄、弟；与自己有共同父亲或母亲的男性", "A male sibling."),
        ],
        "example": "My younger brother is learning to drive.",
    },
    "building": {
        "phonetic": "ˈbɪldɪŋ",
        "senses": [
            ("n", "建筑物；供居住、工作等使用的有顶构筑物", "A roofed structure used for work, shelter, or other activities."),
        ],
        "example": "Our flat is in the building opposite the library.",
    },
    "burn": {
        "phonetic": "bɜːn",
        "senses": [
            ("n", "烧伤、烫伤；高温等造成的皮肤损伤", "An injury to the skin caused by heat or similar exposure."),
            ("v", "燃烧；烧坏或烫伤", "Be on fire or damage something with heat."),
        ],
        "example": "The hot tray left a burn on my wrist.",
    },
    "burst": {
        "phonetic": "bɜːst",
        "senses": [
            ("n", "突然的一阵；短暂而强烈的活动或声音", "A short, sudden release of energy or sound."),
            ("v", "爆裂；突然破开", "Break open suddenly under pressure."),
        ],
        "example": "A burst of laughter came from the kitchen.",
    },
    "business": {
        "phonetic": "ˈbɪznəs",
        "senses": [
            ("n", "生意、商业活动；经营商品或服务的工作", "The activity of selling goods or services."),
            ("n", "企业；从事经营的组织", "A company selling goods or services."),
        ],
        "example": "Business slows down here in winter.",
    },
    "butter": {
        "phonetic": "ˈbʌtə",
        "senses": [
            ("n", "黄油；搅打奶油制成的乳制品", "A solid dairy fat made by churning cream."),
        ],
        "example": "Let the butter soften before spreading it.",
    },
    "canvas": {
        "phonetic": "ˈkænvəs",
        "senses": [
            ("n", "帆布；用来做帐篷、包或画布的厚织物", "Strong woven fabric used for bags, tents, or painting."),
        ],
        "example": "The tent is made of heavy canvas.",
    },
    "care": {
        "phonetic": "keə",
        "senses": [
            ("n", "照料、护理；为他人的健康或需要提供帮助", "Attention given to someone's needs or wellbeing."),
            ("v", "关心；在意某事", "Feel concern or interest."),
        ],
        "example": "He needs extra care after the operation.",
    },
    "cause": {
        "phonetic": "kɔːz",
        "senses": [
            ("n", "原因、起因；使某事发生的因素", "Something that brings about a result."),
            ("v", "导致；引起某种结果", "Bring about an event or condition."),
        ],
        "example": "The cause of the delay is still unclear.",
    },
    "chalk": {
        "phonetic": "tʃɔːk",
        "senses": [
            ("n", "粉笔；用来在黑板上书写的白色或彩色棒", "A stick of soft material used to mark a board."),
        ],
        "example": "She drew a circle on the pavement with chalk.",
    },
    "chance": {
        "phonetic": "tʃɑːns",
        "senses": [
            ("n", "机会；可以尝试或完成某事的时机", "An opportunity to do something."),
            ("n", "可能性；某事发生的概率", "The likelihood that something will happen."),
        ],
        "example": "This is your chance to ask questions.",
    },
    "change": {
        "phonetic": "tʃeɪndʒ",
        "senses": [
            ("n", "变化；原有情况发生的改变", "A difference from an earlier condition."),
            ("n", "零钱；付款后找回的钱", "Coins or money returned after a purchase."),
            ("v", "改变；换成别的事物", "Make different or replace."),
        ],
        "example": "The change in temperature surprised us.",
    },
    "cloth": {
        "phonetic": "klɒθ",
        "senses": [
            ("n", "布料；织成的材料，也指一块擦拭用布", "Woven material or a piece used for wiping."),
        ],
        "example": "Wipe the lens with a soft cloth.",
    },
    "coal": {
        "phonetic": "kəʊl",
        "senses": [
            ("n", "煤；可开采并用作燃料的黑色岩石", "A dark fossil fuel mined from the ground."),
        ],
        "example": "The old furnace still burns coal.",
    },
    "colour": {
        "phonetic": "ˈkʌlə",
        "senses": [
            ("n", "颜色、色彩；物体呈现的红蓝等视觉特征", "A visual quality such as red, blue, or green."),
            ("v", "给……上色；用颜色填涂", "Add colour to a drawing or surface."),
        ],
        "example": "What colour shall we paint the kitchen?",
    },
    "comfort": {
        "phonetic": "ˈkʌmfət",
        "senses": [
            ("n", "安慰；痛苦或忧虑减轻时得到的支持", "Relief or support in a difficult time."),
            ("n", "舒适；身体放松自在的感觉", "Physical ease and freedom from discomfort."),
            ("v", "安慰；使人宽心", "Help someone feel less distressed."),
        ],
        "example": "Her letters brought me great comfort.",
    },
    "committee": {
        "phonetic": "kəˈmɪti",
        "senses": [
            ("n", "委员会；受委派商议或处理事务的一组人", "A group appointed to consider or manage a matter."),
        ],
        "example": "The committee meets on the first Monday of each month.",
    },
    "company": {
        "phonetic": "ˈkʌmpəni",
        "senses": [
            ("n", "公司；经营某项业务的组织", "An organization that conducts business."),
            ("n", "陪伴；有人相伴的状态", "The presence of someone who keeps you from being alone."),
        ],
        "example": "The company repairs old bicycles.",
    },
    "comparison": {
        "phonetic": "kəmˈpærɪsən",
        "senses": [
            ("n", "比较、对照；考察不同事物的异同", "An examination of similarities and differences."),
        ],
        "example": "The website offers a comparison of ticket prices.",
    },
    "competition": {
        "phonetic": "ˌkɒmpəˈtɪʃən",
        "senses": [
            ("n", "竞赛；各方争取胜利或奖项的活动", "An event in which participants try to win."),
            ("n", "竞争；争取同一机会或客户的局面", "Rivalry for the same goal or customers."),
        ],
        "example": "She entered a competition for young photographers.",
    },
    "condition": {
        "phonetic": "kənˈdɪʃən",
        "senses": [
            ("n", "状况；物品或身体目前所处的状态", "The state someone or something is in."),
            ("n", "条件；必须满足的要求", "A requirement that must be met."),
        ],
        "example": "The bike is old but in good condition.",
    },
    "connection": {
        "phonetic": "kəˈnekʃən",
        "senses": [
            ("n", "连接；使设备、地点或想法相互联系的纽带", "A link between things, places, or ideas."),
        ],
        "example": "Our internet connection keeps dropping.",
    },
    "control": {
        "phonetic": "kənˈtrəʊl",
        "senses": [
            ("n", "控制；指挥、调节事物的能力", "The power to direct or regulate something."),
            ("v", "控制；调节某事的发展或运行", "Direct or regulate how something works."),
        ],
        "example": "She regained control of the car.",
    },
    "cook": {
        "phonetic": "kʊk",
        "senses": [
            ("n", "厨师；负责烹制饭菜的人", "A person who prepares meals."),
            ("v", "烹饪；用热加工食物", "Prepare food by heating it."),
        ],
        "example": "The cook makes fresh soup every morning.",
    },
    "copper": {
        "phonetic": "ˈkɒpə",
        "senses": [
            ("n", "铜；导电性能好的红棕色金属", "A reddish metal often used in electrical wiring."),
        ],
        "example": "The plumber replaced the copper pipe.",
    },
    "copy": {
        "phonetic": "ˈkɒpi",
        "senses": [
            ("n", "副本、复印件；按原件复制出的版本", "A duplicate of an original document or object."),
            ("v", "抄写、复制；按原样重现", "Reproduce something from an original."),
        ],
        "example": "Keep a copy of the signed agreement.",
    },
    "cork": {
        "phonetic": "kɔːk",
        "senses": [
            ("n", "软木塞；用于封住瓶口的塞子", "A stopper made from the bark of a cork oak."),
        ],
        "example": "The cork broke as I opened the bottle.",
    },
    "cotton": {
        "phonetic": "ˈkɒtən",
        "senses": [
            ("n", "棉花、棉布；棉纤维及其织成的布料", "Soft plant fibre or fabric made from it."),
        ],
        "example": "Cotton feels cooler than wool in summer.",
    },
    "cough": {
        "phonetic": "kɒf",
        "senses": [
            ("n", "咳嗽；喉咙受刺激时突然呼气的动作或症状", "A sudden expulsion of air from the throat."),
            ("v", "咳嗽；突然有声地呼出空气", "Force air out of the throat noisily."),
        ],
        "example": "My cough kept me awake last night.",
    },
    "country": {
        "phonetic": "ˈkʌntri",
        "senses": [
            ("n", "国家；有自身领土和政府的政治实体", "A territory with its own government."),
            ("n", "乡村；城镇以外的地区", "Land outside towns and cities."),
        ],
        "example": "Which country issued your passport?",
    },
    "cover": {
        "phonetic": "ˈkʌvə",
        "senses": [
            ("n", "罩子、封面；放在外面起保护作用的部分", "An outer layer that protects something."),
            ("v", "覆盖；遮住某物的表面", "Put something over a surface."),
        ],
        "example": "The cover of my notebook got wet.",
    },
    "crack": {
        "phonetic": "kræk",
        "senses": [
            ("n", "裂缝；硬物表面破损形成的细线", "A narrow break in a hard surface."),
            ("v", "裂开；使表面出现裂纹", "Break partly without separating completely."),
        ],
        "example": "There's a crack in the bathroom tile.",
    },
    "credit": {
        "phonetic": "ˈkredɪt",
        "senses": [
            ("n", "赊购、信贷；先取得商品或款项再偿付的安排", "An arrangement allowing payment at a later date."),
            ("n", "功劳；对贡献的认可", "Recognition for an achievement."),
        ],
        "example": "We bought the washing machine on credit.",
    },
    "crime": {
        "phonetic": "kraɪm",
        "senses": [
            ("n", "犯罪行为；违反刑事法律的行为", "An act punishable under criminal law."),
        ],
        "example": "The witness reported the crime that evening.",
    },
    "crush": {
        "phonetic": "krʌʃ",
        "senses": [
            ("v", "压碎、压扁；用力挤压使变形", "Press something hard enough to break or flatten it."),
            ("n", "迷恋；短暂而强烈的爱慕", "A strong, often temporary romantic attraction."),
        ],
        "example": "Crush the garlic with the flat of a knife.",
    },
    "cry": {
        "phonetic": "kraɪ",
        "senses": [
            ("n", "喊叫声；表达痛苦、惊讶或求助的声音", "A loud call expressing emotion or need."),
            ("v", "哭泣；因情绪激动而流泪", "Shed tears because of an emotion."),
        ],
        "example": "We heard a cry for help.",
    },
    "current": {
        "phonetic": "ˈkʌrənt",
        "senses": [
            ("n", "水流、气流或电流；持续朝某方向的流动", "A flow of water, air, or electricity."),
            ("adj", "当前的；现时有效的", "Existing or in effect now."),
        ],
        "example": "The current carried the boat downstream.",
    },
    "curve": {
        "phonetic": "kɜːv",
        "senses": [
            ("n", "曲线、弯道；方向逐渐变化的一段", "A line or bend that changes direction gradually."),
        ],
        "example": "Slow down before the sharp curve.",
    },
    "damage": {
        "phonetic": "ˈdæmɪdʒ",
        "senses": [
            ("n", "损坏、损害；使物品或利益受损的结果", "Harm that reduces condition or usefulness."),
            ("v", "损坏；使功能或价值受损", "Harm the condition or value of something."),
        ],
        "example": "The leak caused damage to the ceiling.",
    },
    "danger": {
        "phonetic": "ˈdeɪndʒə",
        "senses": [
            ("n", "危险；遭受伤害或损失的可能性", "The possibility of harm or loss."),
        ],
        "example": "Stay behind the barrier until the danger has passed.",
    },
    "daughter": {
        "phonetic": "ˈdɔːtə",
        "senses": [
            ("n", "女儿；相对于父母而言的女性子女", "A female child in relation to her parents."),
        ],
        "example": "Their daughter starts school in September.",
    },
    "day": {
        "phonetic": "deɪ",
        "senses": [
            ("n", "一天；日历上的二十四小时或白昼时段", "A calendar period of twenty-four hours or its daylight hours."),
        ],
        "example": "We spent a whole day exploring the coast.",
    },
    "death": {
        "phonetic": "deθ",
        "senses": [
            ("n", "死亡；生命活动的终止", "The end of a person's or animal's life."),
        ],
        "example": "The town planted a tree after her death.",
    },
    "debt": {
        "phonetic": "det",
        "senses": [
            ("n", "债务；借入后有义务偿还的钱", "Money owed to another person or organization."),
        ],
        "example": "It took a year to pay off the debt.",
    },
    "decision": {
        "phonetic": "dɪˈsɪʒən",
        "senses": [
            ("n", "决定；考虑各种选项后作出的选择", "A choice reached after considering alternatives."),
        ],
        "example": "We need a decision by Friday.",
    },
    "degree": {
        "phonetic": "dɪˈɡriː",
        "senses": [
            ("n", "学位；完成大学课程后取得的资格", "A qualification awarded on completing university study."),
            ("n", "程度；温度或角度的计量单位", "An extent or a unit of temperature or angle."),
        ],
        "example": "She earned a degree in physics.",
    },
    "design": {
        "phonetic": "dɪˈzaɪn",
        "senses": [
            ("n", "设计；物品的构造方案或外观安排", "A plan for the form or function of something."),
            ("v", "设计；规划外形和用途", "Plan how something will look or work."),
        ],
        "example": "The new design uses less plastic.",
    },
    "desire": {
        "phonetic": "dɪˈzaɪə",
        "senses": [
            ("n", "渴望；想得到或做某事的强烈愿望", "A strong wish to have or do something."),
            ("v", "渴望得到；迫切希望", "Want something strongly."),
        ],
        "example": "She has a real desire to learn.",
    },
    "destruction": {
        "phonetic": "dɪˈstrʌkʃən",
        "senses": [
            ("n", "毁坏、破坏；使事物不复存在或无法使用", "The act of destroying something beyond use."),
        ],
        "example": "The flood caused widespread destruction.",
    },
    "detail": {
        "phonetic": "ˈdiːteɪl",
        "senses": [
            ("n", "细节；构成整体的一项具体信息", "One particular feature or piece of information."),
        ],
        "example": "Check every detail before signing.",
    },
    "development": {
        "phonetic": "dɪˈveləpmənt",
        "senses": [
            ("n", "发展、发育；事物逐渐成长或改善的过程", "The process of growing or becoming more advanced."),
        ],
        "example": "Sleep plays a part in a child's development.",
    },
    "digestion": {
        "phonetic": "daɪˈdʒestʃən",
        "senses": [
            ("n", "消化；身体分解食物以吸收营养的过程", "The process of breaking down food in the body."),
        ],
        "example": "The diagram shows how digestion works.",
    },
    "direction": {
        "phonetic": "dəˈrekʃən",
        "senses": [
            ("n", "方向；人或物移动或指向的方位", "The course along which someone or something moves."),
        ],
        "example": "We're heading in the wrong direction.",
    },
    "discovery": {
        "phonetic": "dɪˈskʌvəri",
        "senses": [
            ("n", "发现；首次找到或认识到的事物", "The act or result of finding something previously unknown."),
        ],
        "example": "The discovery of the letters changed her research.",
    },
    "discussion": {
        "phonetic": "dɪˈskʌʃən",
        "senses": [
            ("n", "讨论；围绕某个问题交换意见的过程", "A conversation examining a subject or problem."),
        ],
        "example": "Let's leave time for discussion after the talk.",
    },
    "disease": {
        "phonetic": "dɪˈziːz",
        "senses": [
            ("n", "疾病；使身体或器官功能异常的病症", "An illness affecting the body or one of its parts."),
        ],
        "example": "The trees showed no signs of disease.",
    },
    "disgust": {
        "phonetic": "dɪsˈɡʌst",
        "senses": [
            ("n", "厌恶、反感；对令人不快事物的强烈排斥", "A strong feeling of revulsion."),
        ],
        "example": "She wrinkled her nose in disgust.",
    },
    "distance": {
        "phonetic": "ˈdɪstəns",
        "senses": [
            ("n", "距离；两个地点或物体之间相隔的长度", "The space separating two points."),
        ],
        "example": "What's the distance between the two stations?",
    },
    "distribution": {
        "phonetic": "ˌdɪstrɪˈbjuːʃən",
        "senses": [
            ("n", "分发、配送；将物资送往不同的人或地点", "The process of supplying goods to different recipients."),
        ],
        "example": "Volunteers organized the distribution of blankets.",
    },
    "division": {
        "phonetic": "dɪˈvɪʒən",
        "senses": [
            ("n", "划分、分配；把整体分成若干部分", "The separation of a whole into parts."),
            ("n", "除法；求一个数包含多少个另一数的运算", "The arithmetic operation inverse to multiplication."),
        ],
        "example": "We agreed on a fair division of the work.",
    },
    "doubt": {
        "phonetic": "daʊt",
        "senses": [
            ("n", "疑虑；对真实性或可行性缺乏把握", "Uncertainty about whether something is true or possible."),
            ("v", "怀疑；对某事没有把握", "Feel uncertain about something."),
        ],
        "example": "Her explanation left little room for doubt.",
    },
    "drink": {
        "phonetic": "drɪŋk",
        "senses": [
            ("n", "饮料；供人饮用的一份液体", "A liquid intended for drinking or one serving of it."),
            ("v", "喝；吞下液体", "Take liquid into the mouth and swallow it."),
        ],
        "example": "Can I get you a cold drink?",
    },
    "driving": {
        "phonetic": "ˈdraɪvɪŋ",
        "senses": [
            ("n", "驾驶；操控汽车等车辆的活动", "The activity of operating a motor vehicle."),
        ],
        "example": "Driving in heavy rain takes concentration.",
    },
    "dust": {
        "phonetic": "dʌst",
        "senses": [
            ("n", "灰尘；沉积在表面或悬浮在空气中的细小颗粒", "Fine dry particles in the air or on surfaces."),
        ],
        "example": "A thin layer of dust covered the desk.",
    },
    "earth": {
        "phonetic": "ɜːθ",
        "senses": [
            ("n", "泥土；供植物生长的地表土壤", "The soil in which plants grow."),
            ("n", "地球；人类居住的行星，常写作 Earth", "The planet on which we live."),
        ],
        "example": "The rain softened the earth around the roots.",
    },
    "edge": {
        "phonetic": "edʒ",
        "senses": [
            ("n", "边缘；物体表面的尽头或刀具的刃口", "The outer boundary of a surface or a blade's cutting side."),
        ],
        "example": "Keep the glass away from the edge of the table.",
    },
    "education": {
        "phonetic": "ˌedʒʊˈkeɪʃən",
        "senses": [
            ("n", "教育；通过教学或学习获得知识与技能的过程", "The process of gaining knowledge and skills through learning."),
        ],
        "example": "The grant helped her continue her education.",
    },
    "effect": {
        "phonetic": "ɪˈfekt",
        "senses": [
            ("n", "影响、效果；某事引起的变化或结果", "A change brought about by a cause."),
        ],
        "example": "The new timetable had little effect on delays.",
    },
    "end": {
        "phonetic": "end",
        "senses": [
            ("n", "末端、结尾；某物终止的位置或时间", "The point where something finishes."),
            ("v", "结束；使某事停止", "Bring something to a close."),
        ],
        "example": "There's a gate at the end of the path.",
    },
    "error": {
        "phonetic": "ˈerə",
        "senses": [
            ("n", "错误、差错；计算或判断中不正确之处", "A mistake in an action, calculation, or judgement."),
        ],
        "example": "I spotted an error in the total.",
    },
    "event": {
        "phonetic": "ɪˈvent",
        "senses": [
            ("n", "事件；发生的事情或安排好的活动", "Something that happens or an organized occasion."),
        ],
        "example": "The outdoor event was moved indoors.",
    },
    "example": {
        "phonetic": "ɪɡˈzɑːmpəl",
        "senses": [
            ("n", "例子；用来说明规则或观点的具体事例", "A particular case used to illustrate an idea."),
        ],
        "example": "Can you give an example from your own work?",
    },
    "exchange": {
        "phonetic": "ɪksˈtʃeɪndʒ",
        "senses": [
            ("n", "交换；双方互相给予物品或信息", "An act of giving one thing in return for another."),
            ("v", "交换、兑换；用一种东西换另一种", "Give one thing and receive another in return."),
        ],
        "example": "A brief exchange of emails settled the date.",
    },
    "existence": {
        "phonetic": "ɪɡˈzɪstəns",
        "senses": [
            ("n", "存在；实际具有生命或客观存在的状态", "The state of being real or alive."),
        ],
        "example": "Few people knew of the tunnel's existence.",
    },
    "expansion": {
        "phonetic": "ɪkˈspænʃən",
        "senses": [
            ("n", "扩大、扩张；规模、范围或体积的增加", "An increase in size, scope, or volume."),
        ],
        "example": "The expansion of the library took two years.",
    },
    "experience": {
        "phonetic": "ɪkˈspɪəriəns",
        "senses": [
            ("n", "经验；通过亲身实践积累的知识和技能", "Knowledge or skill gained by doing something."),
            ("n", "经历；亲身发生在某人身上的事情", "An event someone lives through."),
            ("v", "经历；亲身感受某事", "Undergo or feel something personally."),
        ],
        "example": "Do you have experience working with children?",
    },
    "expert": {
        "phonetic": "ˈekspɜːt",
        "senses": [
            ("n", "专家；在某个领域拥有专门知识的人", "Someone with specialist knowledge or skill."),
            ("adj", "熟练的；具备专业水平的", "Highly skilled or knowledgeable."),
        ],
        "example": "We asked a local expert to identify the bird.",
    },
    "fact": {
        "phonetic": "fækt",
        "senses": [
            ("n", "事实；能够核实为真的具体情况", "Something known or verifiable as true."),
        ],
        "example": "Check each fact before publishing the story.",
    },
    "fall": {
        "phonetic": "fɔːl",
        "senses": [
            ("n", "跌倒、跌落；从高处向下掉的动作", "A drop from a higher position."),
            ("v", "落下；失去支撑而倒下", "Drop or lose an upright position."),
        ],
        "example": "The helmet protected her during the fall.",
    },
    "family": {
        "phonetic": "ˈfæməli",
        "senses": [
            ("n", "家人、家庭；因亲属等关系联系在一起的人", "People related to one another as a household or kin group."),
        ],
        "example": "My family gets together every Sunday.",
    },
    "father": {
        "phonetic": "ˈfɑːðə",
        "senses": [
            ("n", "父亲；相对于子女而言的男性家长", "A male parent."),
        ],
        "example": "Her father taught her to ride a bike.",
    },
    "fear": {
        "phonetic": "fɪə",
        "senses": [
            ("n", "恐惧、害怕；面对威胁时产生的情绪", "A feeling caused by a perceived threat."),
            ("v", "害怕；担心可能发生的事", "Be afraid of something."),
        ],
        "example": "He overcame his fear of deep water.",
    },
    "feeling": {
        "phonetic": "ˈfiːlɪŋ",
        "senses": [
            ("n", "感受；内心的情绪或身体的感觉", "An emotion or sensation someone experiences."),
        ],
        "example": "I had a strange feeling in my fingertips.",
    },
    "fiction": {
        "phonetic": "ˈfɪkʃən",
        "senses": [
            ("n", "虚构文学；以想象的人物和事件为基础的作品", "Writing about invented characters and events."),
        ],
        "example": "She writes fiction for young readers.",
    },
    "field": {
        "phonetic": "fiːld",
        "senses": [
            ("n", "田地；用于耕作或放牧的一片土地", "An area of land used for crops or animals."),
            ("n", "领域；研究或工作的专业范围", "An area of study or professional work."),
        ],
        "example": "A narrow path crosses the field.",
    },
    "fight": {
        "phonetic": "faɪt",
        "senses": [
            ("n", "打斗、争斗；双方激烈的身体或言语冲突", "A physical struggle or heated conflict."),
            ("v", "搏斗；为某事奋力抗争", "Struggle against someone or for a cause."),
        ],
        "example": "A fight broke out near the exit.",
    },
    "fire": {
        "phonetic": "faɪə",
        "senses": [
            ("n", "火、火灾；物质燃烧时产生热与光的现象", "Burning that produces heat and light."),
            ("v", "解雇；终止某人的雇佣关系", "Dismiss someone from a job."),
        ],
        "example": "We lit a fire to dry our socks.",
    },
    "flame": {
        "phonetic": "fleɪm",
        "senses": [
            ("n", "火焰；燃烧物上方可见的发光部分", "The visible glowing part of a fire."),
        ],
        "example": "Turn the flame down once the water boils.",
    },
    "flight": {
        "phonetic": "flaɪt",
        "senses": [
            ("n", "航班；飞机按航线进行的一次飞行", "A journey made by aircraft."),
            ("n", "飞行；在空中运动的过程", "Movement through the air."),
        ],
        "example": "Our flight leaves shortly after dawn.",
    },
    "flower": {
        "phonetic": "ˈflaʊə",
        "senses": [
            ("n", "花朵；植物通常带有花瓣的繁殖部分", "The often colourful reproductive part of a plant."),
            ("v", "开花；长出花朵", "Produce blooms during a plant's reproductive cycle."),
        ],
        "example": "A single flower grew through the crack.",
    },
    "fold": {
        "phonetic": "fəʊld",
        "senses": [
            ("n", "折痕、褶；材料折叠形成的弯曲部分", "A crease or layer formed by bending material over."),
            ("v", "折叠；将一部分翻到另一部分上", "Bend one part over another."),
        ],
        "example": "Press along the fold with your thumb.",
    },
    "food": {
        "phonetic": "fuːd",
        "senses": [
            ("n", "食物；供人或动物摄取营养的东西", "What people or animals eat for nourishment."),
        ],
        "example": "We packed enough food for the whole walk.",
    },
    "force": {
        "phonetic": "fɔːs",
        "senses": [
            ("n", "力、力量；使物体移动或改变状态的作用", "A push or pull that can change motion."),
            ("v", "强迫；迫使某人或某物行动", "Compel someone or something to act."),
        ],
        "example": "The force of the wind bent the sign.",
    },
    "form": {
        "phonetic": "fɔːm",
        "senses": [
            ("n", "表格；供填写资料的纸质或电子文件", "A document with spaces for information."),
            ("n", "形式、形状；事物呈现的样子", "The shape or arrangement of something."),
            ("v", "形成；使各部分组成整体", "Come together or make into a whole."),
        ],
        "example": "Please sign the form at the bottom.",
    },
    "friend": {
        "phonetic": "frend",
        "senses": [
            ("n", "朋友；相互了解、信任并有感情联系的人", "Someone you know well and care about."),
        ],
        "example": "A friend gave me a lift home.",
    },
    "front": {
        "phonetic": "frʌnt",
        "senses": [
            ("n", "正面、前部；朝前或面向外界的一侧", "The forward-facing side of something."),
        ],
        "example": "There's a small pocket on the front of the bag.",
    },
    "fruit": {
        "phonetic": "fruːt",
        "senses": [
            ("n", "水果；植物结出的可食用果实", "An edible plant product that develops from a flower."),
        ],
        "example": "We buy seasonal fruit at the market.",
    },
    "glass": {
        "phonetic": "ɡlɑːs",
        "senses": [
            ("n", "玻璃；常用于窗户和容器的坚硬透明材料", "A hard, often transparent material used for windows or containers."),
            ("n", "玻璃杯；一杯的量", "A drinking vessel or its contents."),
        ],
        "example": "The shelf is made of thick glass.",
    },
    "gold": {
        "phonetic": "ɡəʊld",
        "senses": [
            ("n", "金、黄金；黄色的贵重金属", "A valuable yellow metal used in jewellery."),
        ],
        "example": "The ring is made of solid gold.",
    },
    "government": {
        "phonetic": "ˈɡʌvənmənt",
        "senses": [
            ("n", "政府；负责治理国家或地区的机构", "The body responsible for governing a country or region."),
        ],
        "example": "The local government funds the library.",
    },
    "grain": {
        "phonetic": "ɡreɪn",
        "senses": [
            ("n", "谷物、谷粒；供食用的禾谷类种子", "Cereal seeds grown for food."),
            ("n", "颗粒；极小的一粒物质", "A tiny individual particle."),
        ],
        "example": "The grain must stay dry during storage.",
    },
    "grass": {
        "phonetic": "ɡrɑːs",
        "senses": [
            ("n", "草；叶片细长、常覆盖地面的植物", "A low plant with narrow leaves covering the ground."),
        ],
        "example": "The grass is still wet with dew.",
    },
    "grip": {
        "phonetic": "ɡrɪp",
        "senses": [
            ("n", "紧握；手抓住物体时的力度或方式", "A firm hold on something."),
            ("v", "抓紧；牢牢握住", "Hold something tightly."),
        ],
        "example": "Keep a firm grip on the rail.",
    },
    "group": {
        "phonetic": "ɡruːp",
        "senses": [
            ("n", "组、群；被放在一起考虑的人或事物", "People or things considered together."),
        ],
        "example": "Our group meets outside the museum.",
    },
    "growth": {
        "phonetic": "ɡrəʊθ",
        "senses": [
            ("n", "生长、增长；体积、数量或能力逐渐增加", "An increase in size, number, or development."),
        ],
        "example": "The rain encouraged new growth in the garden.",
    },
    "guide": {
        "phonetic": "ɡaɪd",
        "senses": [
            ("n", "向导；为他人指路、介绍情况的人", "Someone who leads visitors and explains a place."),
            ("v", "引导；帮助确定方向或作出选择", "Lead someone or help them choose."),
        ],
        "example": "Our guide knew a quieter route.",
    },
    "harbour": {
        "phonetic": "ˈhɑːbə",
        "senses": [
            ("n", "港湾、港口；船只可停靠避风的水域", "A sheltered stretch of water where boats can moor."),
            ("v", "心怀；长时间保有某种想法或感情", "Keep a feeling or suspicion in mind."),
        ],
        "example": "Fishing boats returned to the harbour before dark.",
    },
    "harmony": {
        "phonetic": "ˈhɑːməni",
        "senses": [
            ("n", "和谐；不同的人或事物协调共处的状态", "Peaceful agreement or a pleasing combination."),
            ("n", "和声；不同音高同时发声产生的效果", "Different musical notes sounding together."),
        ],
        "example": "The two families lived together in harmony.",
    },
    "hate": {
        "phonetic": "heɪt",
        "senses": [
            ("n", "憎恨；强烈而持久的厌恶感", "Intense dislike or hostility."),
            ("v", "厌恶、憎恨；非常不喜欢", "Dislike someone or something intensely."),
        ],
        "example": "His letters were full of hate.",
    },
    "hearing": {
        "phonetic": "ˈhɪərɪŋ",
        "senses": [
            ("n", "听力；感知声音的能力", "The ability to perceive sound."),
            ("n", "听证会；正式听取证据或意见的会议", "A formal session for considering evidence."),
        ],
        "example": "She wears earplugs to protect her hearing.",
    },
    "heat": {
        "phonetic": "hiːt",
        "senses": [
            ("n", "热、热量；由温差传递的能量或产生的热感", "Thermal energy or the sensation of warmth."),
            ("v", "加热；使温度升高", "Raise the temperature of something."),
        ],
        "example": "Remove the pan from the heat.",
    },
    "help": {
        "phonetic": "help",
        "senses": [
            ("n", "帮助；别人为解决困难提供的协助", "Assistance offered to someone who needs it."),
            ("v", "帮助；使某事更容易完成", "Make a task easier for someone."),
        ],
        "example": "Thanks for your help with the boxes.",
    },
    "history": {
        "phonetic": "ˈhɪstəri",
        "senses": [
            ("n", "历史；过去发生的事件及对它们的研究", "Past events or the study of them."),
        ],
        "example": "The exhibition explores the history of the port.",
    },
    "hole": {
        "phonetic": "həʊl",
        "senses": [
            ("n", "洞、孔；表面或物体中形成的开口", "An opening in or through a surface."),
        ],
        "example": "There's a hole in my left sock.",
    },
    "hope": {
        "phonetic": "həʊp",
        "senses": [
            ("n", "希望；期待好事发生的心情", "A wish accompanied by the belief that it might come true."),
            ("v", "希望；期待某种结果", "Want a particular outcome to happen."),
        ],
        "example": "The news gave us fresh hope.",
    },
    "hour": {
        "phonetic": "ˈaʊə",
        "senses": [
            ("n", "小时；等于六十分钟的时间单位", "A period of sixty minutes."),
        ],
        "example": "The repair should take about an hour.",
    },
    "humour": {
        "phonetic": "ˈhjuːmə",
        "senses": [
            ("n", "幽默；发现或表达有趣之处的能力", "The ability to see or express what is funny."),
            ("v", "迁就；为使某人高兴而顺着其意愿", "Go along with someone's wishes to please them."),
        ],
        "example": "Her dry humour made the long wait easier.",
    },
    "ice": {
        "phonetic": "aɪs",
        "senses": [
            ("n", "冰；水冻结后形成的固体", "Water in its frozen state."),
        ],
        "example": "A thin layer of ice covered the puddle.",
    },
    "idea": {
        "phonetic": "aɪˈdɪə",
        "senses": [
            ("n", "想法、主意；在头脑中形成的构思", "A thought, suggestion, or plan."),
        ],
        "example": "Whose idea was it to take the ferry?",
    },
    "impulse": {
        "phonetic": "ˈɪmpʌls",
        "senses": [
            ("n", "冲动；突然想采取某项行动的强烈欲望", "A sudden urge to act."),
        ],
        "example": "I bought the ticket on impulse.",
    },
    "increase": {
        "phonetic": "ˈɪŋkriːs, ɪnˈkriːs",
        "senses": [
            ("n", "增加、增长；数量或程度上升的幅度", "A rise in amount, number, or degree."),
            ("v", "增加；使数量或程度上升，重音在后", "Become or make greater in amount."),
        ],
        "example": "We noticed an increase in weekend bookings.",
    },
    "industry": {
        "phonetic": "ˈɪndəstri",
        "senses": [
            ("n", "行业；生产某类商品或服务的经济部门", "A branch of economic activity."),
        ],
        "example": "Many local families work in the fishing industry.",
    },
    "ink": {
        "phonetic": "ɪŋk",
        "senses": [
            ("n", "墨水、油墨；书写或印刷用的有色液体", "Coloured fluid used for writing or printing."),
        ],
        "example": "Let the ink dry before folding the page.",
    },
    "insect": {
        "phonetic": "ˈɪnsekt",
        "senses": [
            ("n", "昆虫；成体通常具有六条腿、三段身体的小动物", "A small animal with six legs and three main body sections as an adult."),
        ],
        "example": "A tiny insect landed on my sleeve.",
    },
    "instrument": {
        "phonetic": "ˈɪnstrəmənt",
        "senses": [
            ("n", "乐器；用来演奏音乐的器具", "A device played to produce musical sounds."),
            ("n", "仪器；供测量或精细操作使用的工具", "A tool for measurement or delicate work."),
        ],
        "example": "Which instrument would you like to learn?",
    },
    "insurance": {
        "phonetic": "ɪnˈʃʊərəns",
        "senses": [
            ("n", "保险；缴费后在约定损失发生时获得赔付的安排", "Financial protection against specified losses in return for payment."),
        ],
        "example": "Does your insurance cover a stolen bike?",
    },
    "interest": {
        "phonetic": "ˈɪntrəst",
        "senses": [
            ("n", "兴趣；想了解或参与某事的愿望", "Curiosity or a desire to be involved."),
            ("n", "利息；借款成本或存款收益", "Money paid for borrowing or depositing funds."),
        ],
        "example": "She developed an interest in local history.",
    },
    "invention": {
        "phonetic": "ɪnˈvenʃən",
        "senses": [
            ("n", "发明；首次设计出的装置、方法或工艺", "A device or method created for the first time."),
        ],
        "example": "His invention makes jars easier to open.",
    },
    "iron": {
        "phonetic": "ˈaɪən",
        "senses": [
            ("n", "铁；用于制造钢等材料的金属元素", "A metal used to make steel."),
            ("n", "熨斗；加热后用于熨平衣物的器具", "A heated tool for smoothing clothes."),
            ("v", "熨烫；用熨斗压平", "Smooth fabric with a heated iron."),
        ],
        "example": "The gate is made of iron.",
    },
    "jelly": {
        "phonetic": "ˈdʒeli",
        "senses": [
            ("n", "果冻；凝固后柔软有弹性的甜食", "A sweet dessert set into a soft, wobbly shape."),
        ],
        "example": "Leave the jelly in the fridge until it sets.",
    },
    "join": {
        "phonetic": "dʒɔɪn",
        "senses": [
            ("v", "加入；成为团体的一员或参加活动", "Become a member or take part in something."),
            ("v", "连接；把两部分接在一起", "Connect two parts together."),
            ("n", "接合处；两部分相接的位置", "The point where two pieces meet."),
        ],
        "example": "May I join you for lunch?",
    },
    "journey": {
        "phonetic": "ˈdʒɜːni",
        "senses": [
            ("n", "旅程；从一个地方到另一个地方的行程", "Travel from one place to another."),
        ],
        "example": "The return journey took less than an hour.",
    },
    "judge": {
        "phonetic": "dʒʌdʒ",
        "senses": [
            ("n", "法官；主持审判并作出裁决的人", "An official who decides cases in court."),
            ("v", "判断、评判；形成评价或作出裁决", "Form an opinion or decide a case."),
        ],
        "example": "The judge asked for more evidence.",
    },
    "jump": {
        "phonetic": "dʒʌmp",
        "senses": [
            ("n", "跳跃；双脚离地向上或向前的动作", "A movement off the ground into the air."),
            ("v", "跳；用腿发力使身体离地", "Push off the ground with the legs."),
        ],
        "example": "One jump took her across the puddle.",
    },
    "kick": {
        "phonetic": "kɪk",
        "senses": [
            ("n", "踢；用脚击打的一下", "A blow delivered with the foot."),
            ("v", "踢、踢动；用脚击打", "Strike something with the foot."),
        ],
        "example": "His kick sent the ball over the fence.",
    },
    "kiss": {
        "phonetic": "kɪs",
        "senses": [
            ("n", "吻；以嘴唇轻触表示感情的动作", "A touch with the lips expressing affection."),
            ("v", "亲吻；用嘴唇触碰", "Touch someone with the lips."),
        ],
        "example": "She gave him a kiss on the cheek.",
    },
    "knowledge": {
        "phonetic": "ˈnɒlɪdʒ",
        "senses": [
            ("n", "知识；通过学习或经验获得的了解", "Understanding gained through study or experience."),
        ],
        "example": "Her knowledge of local plants is impressive.",
    },
    "land": {
        "phonetic": "lænd",
        "senses": [
            ("n", "陆地；与水域相对的地面或一块土地", "Ground as distinct from water, or an area of property."),
            ("v", "降落；抵达地面", "Come down onto the ground."),
        ],
        "example": "After two days at sea we finally saw land.",
    },
    "language": {
        "phonetic": "ˈlæŋɡwɪdʒ",
        "senses": [
            ("n", "语言；群体用于交流的词汇和规则体系", "A system of words and rules used for communication."),
        ],
        "example": "What language do you speak at home?",
    },
    "laugh": {
        "phonetic": "lɑːf",
        "senses": [
            ("n", "笑声；因有趣或开心而发出的声音", "A sound expressing amusement."),
            ("v", "笑出声；发出表示愉快的声音", "Make sounds of amusement."),
        ],
        "example": "I'd recognize her laugh anywhere.",
    },
    "law": {
        "phonetic": "lɔː",
        "senses": [
            ("n", "法律；由公共权力制定和执行的规则", "A rule enforced by a government or court."),
        ],
        "example": "The new law takes effect in June.",
    },
    "lead": {
        "phonetic": "liːd",
        "senses": [
            ("n", "领先地位；在比赛或竞争中占先的优势", "An advantage over other competitors."),
            ("v", "带领；引导某人前往某处", "Guide someone along a route."),
        ],
        "example": "Our team took the lead just before half-time.",
    },
    "learning": {
        "phonetic": "ˈlɜːnɪŋ",
        "senses": [
            ("n", "学习；获得新知识或技能的过程", "The process of acquiring knowledge or skills."),
        ],
        "example": "Learning takes practice as well as patience.",
    },
    "leather": {
        "phonetic": "ˈleðə",
        "senses": [
            ("n", "皮革；动物皮经过处理后制成的耐用材料", "Animal hide treated for use as a durable material."),
        ],
        "example": "The leather on this chair has softened with age.",
    },
    "letter": {
        "phonetic": "ˈletə",
        "senses": [
            ("n", "信件；写给收件人的书面信息", "A written message addressed to someone."),
            ("n", "字母；字母表中的书写符号", "A written character in an alphabet."),
        ],
        "example": "A letter from my aunt arrived this morning.",
    },
    "level": {
        "phonetic": "ˈlevəl",
        "senses": [
            ("n", "水平、程度；按尺度衡量的位置或高度", "A position on a scale of height, quantity, or ability."),
            ("adj", "水平的；两侧高度一致的", "Flat and even in height."),
        ],
        "example": "Check the water level every morning.",
    },
    "lift": {
        "phonetic": "lɪft",
        "senses": [
            ("n", "电梯；在楼层间运送人或货物的设备", "A machine carrying people or goods between floors."),
            ("v", "抬起；使某物向上移动", "Raise something to a higher position."),
        ],
        "example": "Take the lift to the fourth floor.",
    },
    "light": {
        "phonetic": "laɪt",
        "senses": [
            ("n", "光、光线；使人能够看见物体的辐射", "Illumination that makes things visible."),
            ("adj", "轻的；重量较小的", "Weighing relatively little."),
            ("v", "点燃；使某物开始燃烧", "Set something burning."),
        ],
        "example": "Morning light filled the room.",
    },
    "limit": {
        "phonetic": "ˈlɪmɪt",
        "senses": [
            ("n", "限度、上限；允许或可能达到的最大程度", "The greatest amount allowed or possible."),
            ("v", "限制；控制数量或范围", "Restrict the amount or extent."),
        ],
        "example": "There is a limit of two tickets per person.",
    },
    "linen": {
        "phonetic": "ˈlɪnɪn",
        "senses": [
            ("n", "亚麻布；以亚麻纤维织成的布料", "Cloth woven from flax fibres."),
        ],
        "example": "Linen dries quickly in a breeze.",
    },
    "liquid": {
        "phonetic": "ˈlɪkwɪd",
        "senses": [
            ("n", "液体；可流动并随容器改变形状的物质", "A substance that flows and takes its container's shape."),
            ("adj", "液态的；处于流体状态的", "In a state that flows freely."),
        ],
        "example": "Pour the liquid through a fine sieve.",
    },
    "list": {
        "phonetic": "lɪst",
        "senses": [
            ("n", "清单；逐项排列的名称或事项", "A set of items written one after another."),
            ("v", "列出；逐项写明", "Write items in sequence."),
        ],
        "example": "I keep a shopping list on my phone.",
    },
    "look": {
        "phonetic": "lʊk",
        "senses": [
            ("n", "看一眼；有意把视线投向某物", "An act of directing the eyes at something."),
            ("v", "看；把目光投向某处", "Direct your eyes towards something."),
            ("v", "看起来；给人某种印象", "Appear to have a particular quality."),
        ],
        "example": "Take a look at the timetable.",
    },
    "loss": {
        "phonetic": "lɒs",
        "senses": [
            ("n", "丧失、损失；原有事物的失去或减少", "The disappearance or reduction of something valued."),
        ],
        "example": "The drought led to a loss of crops.",
    },
    "love": {
        "phonetic": "lʌv",
        "senses": [
            ("n", "爱、热爱；对人或事物深厚的感情", "Deep affection for a person or strong enjoyment of something."),
            ("v", "爱；非常喜欢", "Feel affection for or enjoy deeply."),
        ],
        "example": "Her love of music started early.",
    },
    "machine": {
        "phonetic": "məˈʃiːn",
        "senses": [
            ("n", "机器；由多个部件协作完成工作的设备", "A device with parts that work together to perform a task."),
        ],
        "example": "The machine sorts parcels by weight.",
    },
    "man": {
        "phonetic": "mæn",
        "senses": [
            ("n", "成年男子；成年的男性", "An adult male person."),
        ],
        "example": "The man at reception found my booking.",
    },
    "manager": {
        "phonetic": "ˈmænɪdʒə",
        "senses": [
            ("n", "经理、负责人；组织人员或管理业务的人", "Someone responsible for running a team or business."),
        ],
        "example": "Ask the manager to approve the change.",
    },
    "mark": {
        "phonetic": "mɑːk",
        "senses": [
            ("n", "痕迹、记号；留在表面上的可见印迹", "A visible sign left on a surface."),
            ("v", "标记；用符号指出位置或信息", "Indicate a position with a sign."),
        ],
        "example": "The cup left a mark on the table.",
    },
    "market": {
        "phonetic": "ˈmɑːkɪt",
        "senses": [
            ("n", "市场、集市；商贩与顾客交易的场所", "A place where people buy and sell goods."),
            ("n", "市场；对某类商品的需求或购买群体", "The demand or customer base for a product."),
        ],
        "example": "The market opens early on Saturdays.",
    },
    "mass": {
        "phonetic": "mæs",
        "senses": [
            ("n", "团、块；聚集在一起的一大片物质", "A large quantity gathered into one body."),
            ("n", "质量；衡量物体惯性的物理量", "A physical measure of a body's inertia."),
        ],
        "example": "A mass of cloud covered the hills.",
    },
    "meal": {
        "phonetic": "miːl",
        "senses": [
            ("n", "一餐；在某一时间一起吃的食物", "Food eaten at one sitting."),
        ],
        "example": "Breakfast is my favourite meal of the day.",
    },
    "measure": {
        "phonetic": "ˈmeʒə",
        "senses": [
            ("n", "措施；为达到目的而采取的行动", "An action taken to achieve a result."),
            ("v", "测量；确定尺寸、数量或程度", "Find the size, amount, or degree of something."),
        ],
        "example": "The gate is a temporary safety measure.",
    },
    "meat": {
        "phonetic": "miːt",
        "senses": [
            ("n", "肉类；用作食物的动物肌肉等组织", "Animal flesh eaten as food."),
        ],
        "example": "Keep raw meat away from the salad.",
    },
    "meeting": {
        "phonetic": "ˈmiːtɪŋ",
        "senses": [
            ("n", "会议、会面；人们按约聚集以讨论事务", "An arranged gathering for discussion."),
        ],
        "example": "The meeting ended ten minutes early.",
    },
    "memory": {
        "phonetic": "ˈmeməri",
        "senses": [
            ("n", "记忆力；保存和回想信息的能力", "The ability to store and recall information."),
            ("n", "回忆；记得的具体经历", "A particular experience that someone remembers."),
        ],
        "example": "She has a remarkable memory for names.",
    },
    "metal": {
        "phonetic": "ˈmetəl",
        "senses": [
            ("n", "金属；通常能导电、可加工成形的材料", "A material such as iron or copper that conducts electricity."),
        ],
        "example": "The metal handle felt cold.",
    },
    "middle": {
        "phonetic": "ˈmɪdəl",
        "senses": [
            ("n", "中间；距两端或四周大致相等的位置", "The central part between outer edges."),
        ],
        "example": "Leave the middle of the room clear.",
    },
    "milk": {
        "phonetic": "mɪlk",
        "senses": [
            ("n", "奶；哺乳动物分泌的乳汁，常指牛奶", "The nourishing liquid produced by female mammals."),
        ],
        "example": "There's milk in the fridge if you want tea.",
    },
    "mind": {
        "phonetic": "maɪnd",
        "senses": [
            ("n", "头脑、心智；思考、记忆和理解的能力", "The part of a person that thinks and remembers."),
            ("v", "介意；对某事感到不便或反感", "Be bothered by something."),
        ],
        "example": "A question came to mind on the way home.",
    },
    "mine": {
        "phonetic": "maɪn",
        "senses": [
            ("n", "矿山、矿井；开采煤或矿石的场所", "A place where coal or minerals are extracted."),
            ("pron", "我的；代替已提到的属于我的事物", "Refer to something belonging to the speaker."),
        ],
        "example": "The old mine closed thirty years ago.",
    },
    "minute": {
        "phonetic": "ˈmɪnɪt",
        "senses": [
            ("n", "分钟；等于六十秒的时间单位", "A period of sixty seconds."),
        ],
        "example": "The next train is due in a minute.",
    },
    "mist": {
        "phonetic": "mɪst",
        "senses": [
            ("n", "薄雾；近地面悬浮的小水滴形成的朦胧气层", "Fine water droplets hanging in the air near the ground."),
        ],
        "example": "The morning mist lifted before noon.",
    },
    "money": {
        "phonetic": "ˈmʌni",
        "senses": [
            ("n", "钱、货币；用于付款和储蓄的交换媒介", "Coins, notes, or funds used to pay for things."),
        ],
        "example": "We saved money by booking early.",
    },
    "month": {
        "phonetic": "mʌnθ",
        "senses": [
            ("n", "月；一年中十二个日历时段之一", "One of the twelve divisions of a calendar year."),
        ],
        "example": "The rent is due at the start of each month.",
    },
    "morning": {
        "phonetic": "ˈmɔːnɪŋ",
        "senses": [
            ("n", "早晨、上午；从清晨到中午的一段时间", "The part of the day before noon."),
        ],
        "example": "I walk past the bakery every morning.",
    },
    "mother": {
        "phonetic": "ˈmʌðə",
        "senses": [
            ("n", "母亲；相对于子女而言的女性家长", "A female parent."),
        ],
        "example": "My mother still has my first school photo.",
    },
    "motion": {
        "phonetic": "ˈməʊʃən",
        "senses": [
            ("n", "运动、移动；物体改变位置的过程", "Movement from one position to another."),
        ],
        "example": "The wheels were already in motion.",
    },
    "mountain": {
        "phonetic": "ˈmaʊntɪn",
        "senses": [
            ("n", "山、高山；明显高出周围地面的大片隆起", "A large natural elevation rising above surrounding land."),
        ],
        "example": "Snow covered the mountain even in July.",
    },
    "move": {
        "phonetic": "muːv",
        "senses": [
            ("n", "行动、举措；为实现目的采取的一步", "An action taken towards a result."),
            ("v", "移动；搬迁或改变位置", "Change position or residence."),
        ],
        "example": "Changing suppliers was a smart move.",
    },
    "music": {
        "phonetic": "ˈmjuːzɪk",
        "senses": [
            ("n", "音乐；按节奏和音高组织的声音", "Sounds arranged using rhythm, pitch, or both."),
        ],
        "example": "We could hear music from the flat upstairs.",
    },
    "name": {
        "phonetic": "neɪm",
        "senses": [
            ("n", "名字、名称；用来称呼某人或某物的词", "A word used to identify a person or thing."),
            ("v", "命名；给出名称", "Give or state a name."),
        ],
        "example": "Please write your name on the label.",
    },
    "nation": {
        "phonetic": "ˈneɪʃən",
        "senses": [
            ("n", "国家、民族；拥有共同政治或文化认同的群体", "A people united by political or cultural identity."),
        ],
        "example": "The whole nation followed the final.",
    },
    "need": {
        "phonetic": "niːd",
        "senses": [
            ("n", "需要；缺少某物而产生的必要性", "A requirement for something essential."),
            ("v", "需要；必须拥有或做某事", "Require something or find it necessary."),
        ],
        "example": "There's a growing need for affordable homes.",
    },
    "news": {
        "phonetic": "njuːz",
        "senses": [
            ("n", "消息、新闻；关于近期事件的新信息，通常不可数", "New information about recent events, treated as uncountable."),
        ],
        "example": "The news was better than we expected.",
    },
    "night": {
        "phonetic": "naɪt",
        "senses": [
            ("n", "夜晚；日落到次日日出之间的时段", "The dark period between sunset and sunrise."),
        ],
        "example": "The village is very quiet at night.",
    },
    "noise": {
        "phonetic": "nɔɪz",
        "senses": [
            ("n", "声音、噪声；尤指不悦耳或扰人的声响", "A sound, especially one that is unwanted."),
        ],
        "example": "A rattling noise woke me up.",
    },
    "note": {
        "phonetic": "nəʊt",
        "senses": [
            ("n", "便条、笔记；简短的书面留言或记录", "A brief written message or reminder."),
            ("n", "音符；具有特定音高的声音", "A musical sound of a particular pitch."),
            ("v", "留意；记录下信息", "Notice or write something down."),
        ],
        "example": "I left a note on the kitchen table.",
    },
    "number": {
        "phonetic": "ˈnʌmbə",
        "senses": [
            ("n", "数字、号码；表示数量、次序或身份的符号", "A value or label used for counting or identification."),
        ],
        "example": "Write your booking number on the envelope.",
    },
    "observation": {
        "phonetic": "ˌɒbzəˈveɪʃən",
        "senses": [
            ("n", "观察；有意识地观看并记录现象", "The act of watching carefully to gather information."),
            ("n", "看法；观察后作出的评论", "A comment based on what someone has noticed."),
        ],
        "example": "We kept the seedlings under observation.",
    },
    "offer": {
        "phonetic": "ˈɒfə",
        "senses": [
            ("n", "提议；表示愿意给予某物或提供帮助", "A proposal to give something or help someone."),
            ("v", "主动提供；表示愿意做某事", "Make something available or volunteer to act."),
        ],
        "example": "I accepted her offer of a lift.",
    },
    "oil": {
        "phonetic": "ɔɪl",
        "senses": [
            ("n", "油；常用于烹饪、润滑或作燃料的油性液体", "A fatty or petroleum-based liquid used for cooking, lubrication, or fuel."),
        ],
        "example": "Heat a little oil in the pan.",
    },
    "operation": {
        "phonetic": "ˌɒpəˈreɪʃən",
        "senses": [
            ("n", "手术；医生为治疗而进行的操作", "A surgical procedure performed as treatment."),
            ("n", "运转；按计划执行的作业", "The running of equipment or a planned activity."),
        ],
        "example": "My aunt is recovering from a knee operation.",
    },
    "opinion": {
        "phonetic": "əˈpɪnjən",
        "senses": [
            ("n", "意见、看法；个人对某事作出的判断", "A personal view or judgement."),
        ],
        "example": "I'd like a second opinion on the design.",
    },
    "order": {
        "phonetic": "ˈɔːdə",
        "senses": [
            ("n", "订单；顾客订购商品或餐食的要求", "A request to supply goods or food."),
            ("n", "次序；事物排列的方式", "The sequence in which things are arranged."),
            ("v", "订购；发出指令", "Request goods or issue a command."),
        ],
        "example": "Our order arrived a day early.",
    },
    "organization": {
        "phonetic": "ˌɔːɡənaɪˈzeɪʃən",
        "senses": [
            ("n", "组织、机构；为共同目的开展活动的团体", "A body of people working towards a common purpose."),
        ],
        "example": "The organization runs a free advice service.",
    },
    "ornament": {
        "phonetic": "ˈɔːnəmənt",
        "senses": [
            ("n", "装饰品；主要用来点缀空间或物品的东西", "An object used chiefly for decoration."),
        ],
        "example": "The glass ornament caught the afternoon light.",
    },
    "owner": {
        "phonetic": "ˈəʊnə",
        "senses": [
            ("n", "所有者、物主；对物品或资产享有所有权的人", "The person to whom something belongs."),
        ],
        "example": "The owner came back for the lost wallet.",
    },
    "page": {
        "phonetic": "peɪdʒ",
        "senses": [
            ("n", "页；书本的一面或屏幕上单独呈现的内容", "One side of a sheet or a single screen of content."),
        ],
        "example": "The recipe is on the next page.",
    },
    "pain": {
        "phonetic": "peɪn",
        "senses": [
            ("n", "疼痛；身体受伤或不适产生的痛感", "Physical suffering or discomfort."),
        ],
        "example": "I felt a sharp pain in my ankle.",
    },
    "paint": {
        "phonetic": "peɪnt",
        "senses": [
            ("n", "油漆、涂料；涂在表面形成颜色或保护层的材料", "A coloured coating spread over a surface."),
            ("v", "涂漆；用颜料作画", "Apply a coating or create a picture with colour."),
        ],
        "example": "Let the paint dry overnight.",
    },
    "paper": {
        "phonetic": "ˈpeɪpə",
        "senses": [
            ("n", "纸；用纤维制成的薄片状书写或包装材料", "Thin sheets made from fibres for writing or wrapping."),
            ("n", "论文；阐述研究或论点的文章", "A written report of research or an argument."),
        ],
        "example": "Wrap the cups in paper before packing them.",
    },
    "part": {
        "phonetic": "pɑːt",
        "senses": [
            ("n", "部分、零件；构成较大整体的一块或一项", "One piece or component of a larger whole."),
            ("v", "分开；离开彼此", "Separate or move away from one another."),
        ],
        "example": "One part of the handle is missing.",
    },
    "paste": {
        "phonetic": "peɪst",
        "senses": [
            ("n", "糊、膏；调成稠状以便涂抹的物质", "A thick, spreadable mixture."),
            ("v", "粘贴；把复制的内容插入新位置", "Stick something down or insert copied content."),
        ],
        "example": "Mix the powder with water to make a paste.",
    },
    "payment": {
        "phonetic": "ˈpeɪmənt",
        "senses": [
            ("n", "付款；为商品、服务或债务支付的钱", "Money given for goods, services, or a debt."),
        ],
        "example": "Your first payment is due on Monday.",
    },
    "peace": {
        "phonetic": "piːs",
        "senses": [
            ("n", "和平、安宁；没有战争、争执或干扰的状态", "Freedom from conflict or disturbance."),
        ],
        "example": "I wanted a little peace after the noisy journey.",
    },
    "person": {
        "phonetic": "ˈpɜːsən",
        "senses": [
            ("n", "个人；作为独立个体的一个人", "An individual human being."),
        ],
        "example": "The lift has room for one more person.",
    },
    "place": {
        "phonetic": "pleɪs",
        "senses": [
            ("n", "地点、位置；人或物所在的地方", "A particular location or position."),
            ("v", "放置；将物体安放在某处", "Put something in a chosen position."),
        ],
        "example": "We found a sheltered place to sit.",
    },
    "plant": {
        "phonetic": "plɑːnt",
        "senses": [
            ("n", "植物；通常有根、茎、叶的生物", "A living organism such as a herb, shrub, or tree."),
            ("v", "栽种；把种子或幼苗放入土中", "Put seeds or young plants into soil."),
            ("n", "工厂；工业生产设施", "A facility where goods or energy are produced."),
        ],
        "example": "Move the plant closer to the window.",
    },
    "play": {
        "phonetic": "pleɪ",
        "senses": [
            ("n", "戏剧；为舞台演出而写的作品", "A dramatic work written for performance."),
            ("v", "玩耍；参加游戏或运动", "Take part in a game or recreation."),
            ("v", "演奏；使乐器发出音乐", "Perform music on an instrument."),
        ],
        "example": "We saw a play at the town hall.",
    },
    "pleasure": {
        "phonetic": "ˈpleʒə",
        "senses": [
            ("n", "乐趣、愉悦；令人满意或开心的感受", "Enjoyment or satisfaction from an experience."),
        ],
        "example": "Walking home by the river is a real pleasure.",
    },
    "point": {
        "phonetic": "pɔɪnt",
        "senses": [
            ("n", "要点；讲话或论证中最重要的意思", "The main idea of a statement or argument."),
            ("n", "尖端；准确的位置", "A sharp end or a precise location."),
            ("v", "指向；用手指或物体示意方向", "Indicate a direction with a finger or object."),
        ],
        "example": "I understand your point about the cost.",
    },
    "poison": {
        "phonetic": "ˈpɔɪzən",
        "senses": [
            ("n", "毒物；进入体内可造成伤害的物质", "A substance capable of harming a living organism."),
        ],
        "example": "Keep poison out of reach of children.",
    },
    "polish": {
        "phonetic": "ˈpɒlɪʃ",
        "senses": [
            ("n", "上光剂；擦亮鞋面或家具用的制剂", "A preparation rubbed onto a surface to give it a shine."),
            ("v", "擦亮；使表面有光泽", "Rub a surface until it shines."),
        ],
        "example": "Use a little polish on the wooden top.",
    },
    "porter": {
        "phonetic": "ˈpɔːtə",
        "senses": [
            ("n", "搬运工；在车站、旅馆等搬运行李的人", "Someone employed to carry luggage."),
        ],
        "example": "The porter helped us with the heavy suitcase.",
    },
    "position": {
        "phonetic": "pəˈzɪʃən",
        "senses": [
            ("n", "位置；某人或某物所在的具体地点或姿势", "The place or arrangement in which something is situated."),
            ("n", "职位；在机构中担任的工作", "A job or role in an organization."),
        ],
        "example": "Mark the position of each chair on the plan.",
    },
    "powder": {
        "phonetic": "ˈpaʊdə",
        "senses": [
            ("n", "粉末；由细小干燥颗粒组成的物质", "A dry substance made of fine particles."),
        ],
        "example": "Grind the seeds into a fine powder.",
    },
    "power": {
        "phonetic": "ˈpaʊə",
        "senses": [
            ("n", "电力、动力；驱动设备运行的能量", "Energy supplied to operate equipment."),
            ("n", "权力；影响或控制他人的能力", "The authority or ability to influence others."),
        ],
        "example": "The storm cut power to the village.",
    },
    "price": {
        "phonetic": "praɪs",
        "senses": [
            ("n", "价格、价钱；购买商品或服务所需金额", "The amount of money charged for something."),
        ],
        "example": "Does the price include delivery?",
    },
    "print": {
        "phonetic": "prɪnt",
        "senses": [
            ("v", "打印、印刷；把文字或图像复制到纸上", "Produce text or images on paper."),
            ("n", "印迹；由接触留下的痕迹", "A mark left by contact with a surface."),
        ],
        "example": "Could you print a copy of the map?",
    },
    "process": {
        "phonetic": "ˈprəʊses",
        "senses": [
            ("n", "过程；为实现结果而进行的一系列步骤", "A series of steps leading to a result."),
            ("v", "处理；按步骤加工材料或信息", "Handle material or information through a series of steps."),
        ],
        "example": "Learning to drive is a gradual process.",
    },
    "produce": {
        "phonetic": "prəˈdjuːs, ˈprɒdjuːs",
        "senses": [
            ("v", "生产、产生；制造产品或带来结果", "Make goods or bring about a result."),
            ("n", "农产品；尤指新鲜果蔬，首音节重读", "Fresh farm products, especially fruit and vegetables."),
        ],
        "example": "These panels produce enough electricity for the house.",
    },
    "profit": {
        "phonetic": "ˈprɒfɪt",
        "senses": [
            ("n", "利润；收入扣除成本后的盈余", "Money left after costs are subtracted from income."),
        ],
        "example": "The shop made a small profit last year.",
    },
    "property": {
        "phonetic": "ˈprɒpəti",
        "senses": [
            ("n", "财产；归某人所有的物品、土地或房屋", "Possessions, including land and buildings."),
            ("n", "性质；材料或物质具有的特征", "A characteristic of a material or substance."),
        ],
        "example": "Please take care of your personal property.",
    },
    "prose": {
        "phonetic": "prəʊz",
        "senses": [
            ("n", "散文体；区别于诗歌的普通连续书写形式", "Writing in ordinary sentences and paragraphs rather than verse."),
        ],
        "example": "Her prose is clear and easy to follow.",
    },
    "protest": {
        "phonetic": "ˈprəʊtest, prəˈtest",
        "senses": [
            ("n", "抗议；公开表达反对的言行或活动", "A public expression of objection."),
            ("v", "抗议；提出反对，重音在后", "Express strong disagreement."),
        ],
        "example": "Residents held a protest outside the station.",
    },
    "pull": {
        "phonetic": "pʊl",
        "senses": [
            ("n", "拉、牵引；向自己或指定方向用力的一下", "An act of drawing something towards you."),
            ("v", "拉动；朝自身方向牵引", "Draw something towards you by force."),
        ],
        "example": "Give the cord a gentle pull.",
    },
    "punishment": {
        "phonetic": "ˈpʌnɪʃmənt",
        "senses": [
            ("n", "惩罚、处罚；因违规而施加的不利后果", "A penalty imposed for wrongdoing."),
        ],
        "example": "The team received a fine as punishment.",
    },
    "purpose": {
        "phonetic": "ˈpɜːpəs",
        "senses": [
            ("n", "目的、用途；做某事的意图或物品的功能", "The reason for an action or the function of an object."),
        ],
        "example": "What is the purpose of this switch?",
    },
    "push": {
        "phonetic": "pʊʃ",
        "senses": [
            ("n", "推力；使物体朝远离自己的方向移动的一下", "An act of pressing something away from you."),
            ("v", "推；向前施力", "Press against something to move it away."),
        ],
        "example": "The gate opened with a gentle push.",
    },
    "quality": {
        "phonetic": "ˈkwɒləti",
        "senses": [
            ("n", "质量、品质；事物好坏或优劣的程度", "The standard of how good something is."),
            ("n", "特质；突出的性格或属性", "A distinctive characteristic."),
        ],
        "example": "The quality of the recording surprised me.",
    },
    "question": {
        "phonetic": "ˈkwestʃən",
        "senses": [
            ("n", "问题；为获得信息而说出或写下的话", "Words used to ask for information."),
            ("v", "质疑；向某人提问", "Express doubt or ask someone for information."),
        ],
        "example": "Can I ask a question about the route?",
    },
    "rain": {
        "phonetic": "reɪn",
        "senses": [
            ("n", "雨；从云中落下的水滴", "Water falling from clouds in drops."),
            ("v", "下雨；雨水从空中落下", "Fall from the sky in drops."),
        ],
        "example": "Heavy rain delayed the match.",
    },
    "range": {
        "phonetic": "reɪndʒ",
        "senses": [
            ("n", "范围；从最低到最高或从一端到另一端的跨度", "The span between limits or a variety of options."),
        ],
        "example": "The shop stocks a wide range of sizes.",
    },
    "rate": {
        "phonetic": "reɪt",
        "senses": [
            ("n", "速率；按单位时间或数量计算的比率", "An amount measured relative to time or another quantity."),
            ("v", "评价；按等级打分", "Assign a value or score."),
        ],
        "example": "The heart monitor shows my pulse rate.",
    },
    "ray": {
        "phonetic": "reɪ",
        "senses": [
            ("n", "光线；沿一定方向传播的一束光", "A narrow beam of light."),
        ],
        "example": "A ray of sunlight reached the floor.",
    },
    "reaction": {
        "phonetic": "riˈækʃən",
        "senses": [
            ("n", "反应；受到刺激或得知消息后的回应", "A response to a stimulus or event."),
        ],
        "example": "Her first reaction was to laugh.",
    },
    "reading": {
        "phonetic": "ˈriːdɪŋ",
        "senses": [
            ("n", "阅读；理解书面文字的活动", "The activity of interpreting written words."),
            ("n", "读数；仪器显示的测量值", "A value shown by a measuring instrument."),
        ],
        "example": "Reading aloud helps me notice the rhythm.",
    },
    "reason": {
        "phonetic": "ˈriːzən",
        "senses": [
            ("n", "理由、原因；解释某事发生或某人行动的依据", "An explanation for an event or decision."),
        ],
        "example": "Did she give a reason for leaving early?",
    },
    "record": {
        "phonetic": "ˈrekɔːd, rɪˈkɔːd",
        "senses": [
            ("n", "记录；为日后查阅而保存的信息", "Information kept for future reference."),
            ("v", "记录、录制；保存文字、声音或影像，重音在后", "Capture information, sound, or images for later use."),
        ],
        "example": "Keep a record of each payment.",
    },
    "regret": {
        "phonetic": "rɪˈɡret",
        "senses": [
            ("n", "遗憾、后悔；希望过去的决定有所不同的心情", "Sadness about a past action or missed opportunity."),
            ("v", "后悔；为某事感到遗憾", "Wish a past decision had been different."),
        ],
        "example": "My only regret was leaving so soon.",
    },
    "relation": {
        "phonetic": "rɪˈleɪʃən",
        "senses": [
            ("n", "关系、联系；两个事物彼此相关的方式", "A connection between things or ideas."),
            ("n", "亲属；有亲属关系的人", "A member of one's extended family."),
        ],
        "example": "The graph shows the relation between speed and distance.",
    },
    "religion": {
        "phonetic": "rɪˈlɪdʒən",
        "senses": [
            ("n", "宗教；关于神圣事物的信仰与实践体系", "A system of spiritual beliefs and practices."),
        ],
        "example": "The course explores religion in everyday life.",
    },
    "representative": {
        "phonetic": "ˌreprɪˈzentətɪv",
        "senses": [
            ("n", "代表；受委托为某人或团体发言、办事的人", "Someone authorized to speak or act for others."),
            ("adj", "有代表性的；能反映整体特点的", "Typical of a wider group."),
        ],
        "example": "Our representative raised the issue at the meeting.",
    },
    "request": {
        "phonetic": "rɪˈkwest",
        "senses": [
            ("n", "请求；礼貌或正式地要求得到帮助或物品", "A polite or formal act of asking."),
            ("v", "请求；正式提出要求", "Ask for something formally."),
        ],
        "example": "The hotel agreed to our request for a quiet room.",
    },
    "respect": {
        "phonetic": "rɪˈspekt",
        "senses": [
            ("n", "尊重、敬意；重视他人的能力、权利或意愿", "Regard for someone's qualities, rights, or wishes."),
            ("v", "尊重；遵守界限或意愿", "Show consideration for rights or wishes."),
        ],
        "example": "She earned the respect of the whole team.",
    },
    "rest": {
        "phonetic": "rest",
        "senses": [
            ("n", "休息；暂时停止工作或活动以恢复体力", "A period of recovery without activity."),
            ("n", "其余部分；剩下的人或物", "What remains of a group or amount."),
            ("v", "休息；让身体恢复", "Stop activity to recover."),
        ],
        "example": "Take a short rest before we continue.",
    },
    "reward": {
        "phonetic": "rɪˈwɔːd",
        "senses": [
            ("n", "奖赏、报酬；为表彰行为或成就而给予的东西", "Something given in recognition of an action."),
        ],
        "example": "They offered a reward for the missing dog.",
    },
    "rhythm": {
        "phonetic": "ˈrɪðəm",
        "senses": [
            ("n", "节奏；声音或动作有规律的重复模式", "A recurring pattern of beats or movements."),
        ],
        "example": "Tap your foot to the rhythm.",
    },
    "rice": {
        "phonetic": "raɪs",
        "senses": [
            ("n", "稻米、米饭；稻谷的可食用籽粒及其熟食", "Edible grains of the rice plant, raw or cooked."),
        ],
        "example": "Rinse the rice before cooking it.",
    },
    "river": {
        "phonetic": "ˈrɪvə",
        "senses": [
            ("n", "河流；沿固定河道流动的天然水体", "A natural stream flowing along a channel."),
        ],
        "example": "The river rises quickly after heavy rain.",
    },
    "road": {
        "phonetic": "rəʊd",
        "senses": [
            ("n", "道路、公路；车辆或行人通行的路线", "A route built or used for travel."),
        ],
        "example": "The road narrows just beyond the bridge.",
    },
    "roll": {
        "phonetic": "rəʊl",
        "senses": [
            ("n", "卷、卷状物；卷成圆筒形的一份材料", "A length of material wound into a cylinder."),
            ("v", "滚动；使物体转动前进", "Turn over and over while moving."),
        ],
        "example": "We used a whole roll of tape.",
    },
    "room": {
        "phonetic": "ruːm",
        "senses": [
            ("n", "房间；建筑物内由墙体划分的空间", "An enclosed part of a building."),
            ("n", "空间、余地；可容纳人或物的地方", "Available space for someone or something."),
        ],
        "example": "The smallest room gets the most sunlight.",
    },
    "rub": {
        "phonetic": "rʌb",
        "senses": [
            ("v", "擦、揉；施力在表面来回移动", "Move a hand or object repeatedly against a surface."),
        ],
        "example": "Rub the stain gently with a damp cloth.",
    },
    "rule": {
        "phonetic": "ruːl",
        "senses": [
            ("n", "规则、规定；约束行为的明确要求", "A requirement governing behaviour."),
            ("v", "统治；行使最高管理权", "Exercise governing authority."),
        ],
        "example": "The first rule is to wear a helmet.",
    },
    "run": {
        "phonetic": "rʌn",
        "senses": [
            ("n", "跑步；一次连续奔跑的活动", "A period of moving on foot at speed."),
            ("v", "跑；经营机构或使设备运转", "Move at speed on foot, manage a business, or operate equipment."),
        ],
        "example": "I went for a run before breakfast.",
    },
    "salt": {
        "phonetic": "sɔːlt",
        "senses": [
            ("n", "食盐；用来调味或保存食物的结晶物质", "A crystalline substance used to season or preserve food."),
        ],
        "example": "Taste the soup before adding salt.",
    },
    "sand": {
        "phonetic": "sænd",
        "senses": [
            ("n", "沙、沙子；由细小岩石颗粒组成的物质", "Loose grains of rock found on beaches and elsewhere."),
        ],
        "example": "Shake the sand out of your shoes.",
    },
    "scale": {
        "phonetic": "skeɪl",
        "senses": [
            ("n", "比例尺；图示尺寸与实物尺寸的比例", "The ratio of a drawing's dimensions to actual dimensions."),
            ("n", "规模；衡量大小或程度的尺度", "The extent or relative size of something."),
            ("n", "鳞片；覆盖鱼或爬行动物体表的小片", "A small protective plate on an animal's skin."),
        ],
        "example": "Check the scale before measuring the route.",
    },
    "science": {
        "phonetic": "ˈsaɪəns",
        "senses": [
            ("n", "科学；通过观察和实验系统研究世界的活动", "Systematic study based on observation and experiment."),
        ],
        "example": "The children tested magnets in science class.",
    },
    "sea": {
        "phonetic": "siː",
        "senses": [
            ("n", "海、海洋；大片的咸水水域", "A large body of salt water."),
        ],
        "example": "We could smell the sea before we saw it.",
    },
    "seat": {
        "phonetic": "siːt",
        "senses": [
            ("n", "座位；供一个人坐的位置", "A place designed for someone to sit."),
        ],
        "example": "Is the seat by the window free?",
    },
    "secretary": {
        "phonetic": "ˈsekrətri",
        "senses": [
            ("n", "秘书；负责通信、日程或会议事务的人", "A person handling correspondence, schedules, or meeting records."),
        ],
        "example": "The club secretary sent out the minutes.",
    },
    "selection": {
        "phonetic": "sɪˈlekʃən",
        "senses": [
            ("n", "可选品种；供挑选的一组人或物", "A set of options available to choose from."),
            ("n", "挑选；从若干选项中选取的过程", "The process of choosing from alternatives."),
        ],
        "example": "The bakery has a good selection of rolls.",
    },
    "self": {
        "phonetic": "self",
        "senses": [
            ("n", "自我、本性；一个人独特的身份和性格", "A person's individual identity and character."),
        ],
        "example": "After a good rest she felt like her old self.",
    },
    "sense": {
        "phonetic": "sens",
        "senses": [
            ("n", "感觉、感官；感知外界刺激的能力", "A faculty for perceiving the world."),
            ("n", "意思、义项；词语在特定语境中的含义", "A particular meaning of a word."),
            ("v", "察觉；凭感觉意识到", "Detect or become aware of something."),
        ],
        "example": "My sense of smell returned slowly.",
    },
    "servant": {
        "phonetic": "ˈsɜːvənt",
        "senses": [
            ("n", "佣人；受雇在他人家中做家务的人", "Someone employed to do domestic work in a household."),
        ],
        "example": "Her grandfather worked as a servant in a large house.",
    },
    "sex": {
        "phonetic": "seks",
        "senses": [
            ("n", "性别；依据生殖相关生物特征所作的分类", "A biological classification associated with reproductive traits."),
            ("n", "性行为；人与人之间的性活动", "Sexual activity between people."),
        ],
        "example": "The vet checked the sex of each kitten.",
    },
    "shade": {
        "phonetic": "ʃeɪd",
        "senses": [
            ("n", "阴凉处；光线被遮挡后形成的区域", "An area sheltered from direct sunlight."),
            ("n", "色调；同一颜色的某种深浅变化", "A particular variation of a colour."),
        ],
        "example": "We ate lunch in the shade.",
    },
    "shake": {
        "phonetic": "ʃeɪk",
        "senses": [
            ("n", "摇动；短促往复的动作", "A brief back-and-forth movement."),
            ("v", "摇晃；颤抖或使物体来回移动", "Move back and forth or tremble."),
        ],
        "example": "Give the bottle a shake before pouring.",
    },
    "shame": {
        "phonetic": "ʃeɪm",
        "senses": [
            ("n", "羞耻、羞愧；因过失或失面子而难受的感情", "Distress about one's conduct or loss of dignity."),
            ("n", "憾事；令人失望或可惜的情况", "A regrettable or disappointing situation."),
        ],
        "example": "He felt a pang of shame after lying.",
    },
    "shock": {
        "phonetic": "ʃɒk",
        "senses": [
            ("n", "震惊；突发事件引起的强烈心理反应", "A sudden feeling of distress or surprise."),
        ],
        "example": "The closure came as a shock to residents.",
    },
    "side": {
        "phonetic": "saɪd",
        "senses": [
            ("n", "侧面、一边；物体或空间的一侧", "One surface, edge, or half of something."),
        ],
        "example": "The entrance is on the left side of the building.",
    },
    "sign": {
        "phonetic": "saɪn",
        "senses": [
            ("n", "标牌；以文字或符号传递指示的牌子", "A notice displaying information or instructions."),
            ("n", "迹象；提示某种情况的信号", "Evidence that something is present or happening."),
            ("v", "签名；以署名确认文件", "Write one's name to approve a document."),
        ],
        "example": "Follow the sign for the station.",
    },
    "silk": {
        "phonetic": "sɪlk",
        "senses": [
            ("n", "丝、丝绸；蚕丝及其织成的光滑织物", "A fine fibre from silkworm cocoons or fabric woven from it."),
        ],
        "example": "Wash the silk scarf by hand.",
    },
    "silver": {
        "phonetic": "ˈsɪlvə",
        "senses": [
            ("n", "银；一种有光泽的灰白色贵金属", "A shiny, pale metal used in jewellery and coins."),
        ],
        "example": "The spoon is solid silver.",
    },
    "sister": {
        "phonetic": "ˈsɪstə",
        "senses": [
            ("n", "姐妹；与自己有共同父亲或母亲的女性", "A female sibling."),
        ],
        "example": "My sister lent me her bicycle.",
    },
    "size": {
        "phonetic": "saɪz",
        "senses": [
            ("n", "尺寸、大小；物体的尺度或衣物的号型", "The dimensions of something or a clothing measurement."),
        ],
        "example": "Do these boots come in a larger size?",
    },
    "sky": {
        "phonetic": "skaɪ",
        "senses": [
            ("n", "天空；从地面向上看见的广阔空间", "The expanse visible above the earth."),
        ],
        "example": "Not a single cloud crossed the sky.",
    },
    "sleep": {
        "phonetic": "sliːp",
        "senses": [
            ("n", "睡眠；身体休息、意识减弱的自然状态", "A natural resting state with reduced awareness."),
            ("v", "睡觉；进入或保持睡眠状态", "Be in a state of sleep."),
        ],
        "example": "I need a full night's sleep.",
    },
    "slip": {
        "phonetic": "slɪp",
        "senses": [
            ("n", "滑倒、打滑；脚失去抓地力的一下", "A sudden loss of footing."),
            ("v", "滑动、滑倒；无意中失去立足点", "Slide unintentionally or lose one's footing."),
            ("n", "纸条；狭小的一片纸", "A small piece of paper."),
        ],
        "example": "One slip on the wet steps bruised my knee.",
    },
    "slope": {
        "phonetic": "sləʊp",
        "senses": [
            ("n", "斜坡；向上或向下倾斜的地面", "Ground that rises or falls at an angle."),
        ],
        "example": "The path follows a gentle slope.",
    },
    "smash": {
        "phonetic": "smæʃ",
        "senses": [
            ("v", "砸碎、摔破；猛烈撞击使物体破裂", "Break something violently into pieces."),
            ("n", "撞击声；猛烈破碎的声响", "The sound of a violent impact."),
        ],
        "example": "Pack the glasses carefully so they don't smash.",
    },
    "smell": {
        "phonetic": "smel",
        "senses": [
            ("n", "气味；鼻子能感知的味道", "An odour perceived through the nose."),
            ("v", "闻到；散发某种气味", "Detect an odour or give one off."),
        ],
        "example": "The smell of bread drew us inside.",
    },
    "smile": {
        "phonetic": "smaɪl",
        "senses": [
            ("n", "微笑；嘴角上扬表达友好或喜悦的表情", "A facial expression of friendliness or pleasure."),
            ("v", "微笑；露出笑容", "Show amusement or friendliness with the face."),
        ],
        "example": "Her smile put the patient at ease.",
    },
    "smoke": {
        "phonetic": "sməʊk",
        "senses": [
            ("n", "烟；燃烧时释放到空气中的气体和微粒", "Airborne gases and particles produced by burning."),
        ],
        "example": "Smoke drifted from the chimney.",
    },
    "sneeze": {
        "phonetic": "sniːz",
        "senses": [
            ("n", "喷嚏；鼻腔受刺激时突然喷气的反应", "A sudden involuntary expulsion of air through nose and mouth."),
            ("v", "打喷嚏；因刺激而突然喷气", "Expel air suddenly in response to irritation."),
        ],
        "example": "A loud sneeze broke the silence.",
    },
    "snow": {
        "phonetic": "snəʊ",
        "senses": [
            ("n", "雪；由冰晶形成、从天空飘落的降水", "Ice crystals falling in flakes or lying on the ground."),
        ],
        "example": "Fresh snow covered the tracks.",
    },
    "soap": {
        "phonetic": "səʊp",
        "senses": [
            ("n", "肥皂；与水配合使用的清洁用品", "A cleaning substance used with water."),
        ],
        "example": "Wash the bowl with soap and warm water.",
    },
    "society": {
        "phonetic": "səˈsaɪəti",
        "senses": [
            ("n", "社会；共同生活并形成制度与习俗的人群", "People living together within shared institutions and customs."),
            ("n", "社团；为共同兴趣组成的组织", "A group formed around a shared interest."),
        ],
        "example": "The exhibition explores the role of music in society.",
    },
    "son": {
        "phonetic": "sʌn",
        "senses": [
            ("n", "儿子；相对于父母而言的男性子女", "A male child in relation to his parents."),
        ],
        "example": "Their son plays the violin.",
    },
    "song": {
        "phonetic": "sɒŋ",
        "senses": [
            ("n", "歌曲；配有曲调、通常供演唱的作品", "A piece of music with words for singing."),
        ],
        "example": "I still remember the song we sang at school.",
    },
    "sort": {
        "phonetic": "sɔːt",
        "senses": [
            ("n", "种类；具有共同特点的一类事物", "A category of similar things."),
            ("v", "分类；按一定顺序整理", "Arrange items by category or order."),
        ],
        "example": "What sort of paint did you use?",
    },
    "sound": {
        "phonetic": "saʊnd",
        "senses": [
            ("n", "声音；人耳能感知的振动", "Vibrations that can be heard."),
            ("v", "听起来；给听者某种印象", "Give a particular impression when heard."),
            ("adj", "可靠的；状况良好的", "Reliable or in good condition."),
        ],
        "example": "The sound of footsteps faded away.",
    },
    "soup": {
        "phonetic": "suːp",
        "senses": [
            ("n", "汤、羹；由蔬菜、肉等与液体烹制的食物", "A liquid dish made with vegetables, meat, or other ingredients."),
        ],
        "example": "The soup needs a little more pepper.",
    },
    "space": {
        "phonetic": "speɪs",
        "senses": [
            ("n", "空间、空位；可供容纳或活动的地方", "Room available for movement or storage."),
            ("n", "太空；地球大气层以外的区域", "The region beyond the earth's atmosphere."),
        ],
        "example": "Leave enough space for the door to open.",
    },
    "stage": {
        "phonetic": "steɪdʒ",
        "senses": [
            ("n", "阶段；过程中特征明确的一段时期", "A distinct period in a process."),
            ("n", "舞台；供演员表演的平台", "A platform where performers appear."),
        ],
        "example": "We're at the planning stage of the project.",
    },
    "start": {
        "phonetic": "stɑːt",
        "senses": [
            ("n", "开端、起点；活动或过程开始之处", "The beginning of an activity or period."),
            ("v", "开始、启动；使活动或机器运转", "Begin an activity or set equipment in motion."),
        ],
        "example": "The train was late from the start.",
    },
    "statement": {
        "phonetic": "ˈsteɪtmənt",
        "senses": [
            ("n", "陈述、声明；明确表达事实或立场的话", "A spoken or written declaration of facts or views."),
            ("n", "对账单；账户收支的明细记录", "A summary of transactions in an account."),
        ],
        "example": "The council issued a statement about the closure.",
    },
    "steam": {
        "phonetic": "stiːm",
        "senses": [
            ("n", "蒸汽；水加热后形成的气体，也指可见白雾", "Water in gaseous form or the visible mist above hot water."),
            ("v", "蒸；用热蒸汽加热食物", "Cook food using hot vapour."),
        ],
        "example": "Steam rose from the bowl.",
    },
    "steel": {
        "phonetic": "stiːl",
        "senses": [
            ("n", "钢；以铁和碳为主要成分的合金", "An alloy based on iron and carbon."),
        ],
        "example": "The bridge rests on steel beams.",
    },
    "step": {
        "phonetic": "step",
        "senses": [
            ("n", "一步、脚步；一次抬脚向前的动作", "One movement of the foot when walking."),
            ("n", "步骤；完成任务的一个环节", "One action in a sequence."),
        ],
        "example": "Take a step back from the edge.",
    },
    "stitch": {
        "phonetic": "stɪtʃ",
        "senses": [
            ("n", "一针、针脚；针线穿过布料形成的线迹", "A single loop or pass of thread in sewing."),
            ("v", "缝；用针线连接或修补", "Join or repair with needle and thread."),
        ],
        "example": "The last stitch came loose.",
    },
    "stone": {
        "phonetic": "stəʊn",
        "senses": [
            ("n", "石头、石料；天然岩石或其碎块", "Natural rock or a piece of it."),
        ],
        "example": "A flat stone held the gate open.",
    },
    "stop": {
        "phonetic": "stɒp",
        "senses": [
            ("n", "停靠站；车辆按线路停车的地点", "A place where a bus or train regularly halts."),
            ("v", "停止；终止移动或活动", "Cease moving or end an activity."),
        ],
        "example": "The next stop is the hospital.",
    },
    "story": {
        "phonetic": "ˈstɔːri",
        "senses": [
            ("n", "故事、叙述；按一定顺序讲述的事件", "An account of real or imagined events."),
        ],
        "example": "Tell me the story behind that photograph.",
    },
    "stretch": {
        "phonetic": "stretʃ",
        "senses": [
            ("n", "一段；连续延伸的一段路程、地域或时间", "An uninterrupted length of space or time."),
            ("v", "伸展、拉伸；使长度增加或舒展身体", "Extend the body or pull material longer."),
        ],
        "example": "That stretch of coast is popular with walkers.",
    },
    "structure": {
        "phonetic": "ˈstrʌktʃə",
        "senses": [
            ("n", "结构；各组成部分的排列和组织方式", "The way the parts of a whole are arranged."),
            ("n", "建筑物；由部件搭成的构筑物", "Something built from connected parts."),
        ],
        "example": "The diagram shows the structure of a leaf.",
    },
    "substance": {
        "phonetic": "ˈsʌbstəns",
        "senses": [
            ("n", "物质；具有一定性质、构成物体的材料", "A type of matter with particular properties."),
        ],
        "example": "A sticky substance covered the handle.",
    },
    "sugar": {
        "phonetic": "ˈʃʊɡə",
        "senses": [
            ("n", "糖；常用来给食物增加甜味的结晶物质", "A sweet crystalline ingredient used in food and drink."),
        ],
        "example": "Do you take sugar in your coffee?",
    },
    "suggestion": {
        "phonetic": "səˈdʒestʃən",
        "senses": [
            ("n", "建议、提议；供他人考虑的想法", "An idea offered for someone to consider."),
        ],
        "example": "Her suggestion saved us a second trip.",
    },
    "summer": {
        "phonetic": "ˈsʌmə",
        "senses": [
            ("n", "夏季；春季与秋季之间通常最热的季节", "The warm season between spring and autumn."),
        ],
        "example": "The ferry runs daily in summer.",
    },
    "support": {
        "phonetic": "səˈpɔːt",
        "senses": [
            ("n", "支持、援助；帮助某人应对困难的资源或行动", "Help that enables someone to cope or succeed."),
            ("v", "支撑；支持某人或某项主张", "Bear weight or give assistance or approval."),
        ],
        "example": "We couldn't have finished without her support.",
    },
    "surprise": {
        "phonetic": "səˈpraɪz",
        "senses": [
            ("n", "惊讶；意外的事情引起的感受，也指意外之事", "A feeling or event that arises unexpectedly."),
            ("v", "使惊讶；出乎某人意料", "Cause someone to feel astonished."),
        ],
        "example": "Finding a garden on the roof was a surprise.",
    },
    "swim": {
        "phonetic": "swɪm",
        "senses": [
            ("n", "游泳；一次在水中游动的活动", "An occasion of moving through water for exercise or pleasure."),
            ("v", "游泳；靠身体动作在水中前进", "Move through water using the body."),
        ],
        "example": "We went for a swim before lunch.",
    },
    "system": {
        "phonetic": "ˈsɪstəm",
        "senses": [
            ("n", "系统；相互配合以完成特定功能的各个部分", "Connected parts working together for a purpose."),
        ],
        "example": "The heating system switches off at night.",
    },
    "talk": {
        "phonetic": "tɔːk",
        "senses": [
            ("n", "谈话；围绕某事的交谈或公开讲话", "A conversation or a speech on a subject."),
            ("v", "交谈；用语言交流", "Speak with someone or discuss a subject."),
        ],
        "example": "We had a long talk about the move.",
    },
    "taste": {
        "phonetic": "teɪst",
        "senses": [
            ("n", "味道；食物或饮品在舌头上产生的感觉", "The flavour perceived when eating or drinking."),
            ("v", "品尝；尝起来具有某种味道", "Sample a flavour or have a particular flavour."),
        ],
        "example": "Lemon gives the sauce a fresh taste.",
    },
    "tax": {
        "phonetic": "tæks",
        "senses": [
            ("n", "税款；政府依法对收入、交易等征收的钱", "Money charged by a government on income, purchases, or property."),
        ],
        "example": "The price already includes tax.",
    },
    "teaching": {
        "phonetic": "ˈtiːtʃɪŋ",
        "senses": [
            ("n", "教学；指导别人学习知识或技能的工作", "The work of helping others learn knowledge or skills."),
        ],
        "example": "Teaching takes up most of her working week.",
    },
    "tendency": {
        "phonetic": "ˈtendənsi",
        "senses": [
            ("n", "倾向；在某些条件下经常表现出的行为或趋势", "A habitual inclination or likelihood of behaving a certain way."),
        ],
        "example": "I have a tendency to speak too fast.",
    },
    "test": {
        "phonetic": "test",
        "senses": [
            ("n", "测试、检验；用来检查能力、质量或状况的程序", "A procedure for checking ability, quality, or condition."),
            ("v", "测试；通过检查验证", "Check performance through a trial."),
        ],
        "example": "The final test checks the battery life.",
    },
    "theory": {
        "phonetic": "ˈθɪəri",
        "senses": [
            ("n", "理论；解释现象的一套连贯观点", "A system of ideas explaining observed phenomena."),
        ],
        "example": "The new results support her theory.",
    },
    "thing": {
        "phonetic": "θɪŋ",
        "senses": [
            ("n", "东西、事物；指未具体命名的对象或事项", "An object or matter whose precise name is not specified."),
        ],
        "example": "What's the one thing we still need to pack?",
    },
    "thought": {
        "phonetic": "θɔːt",
        "senses": [
            ("n", "想法、念头；头脑中形成的一个观点", "An idea formed in the mind."),
            ("n", "思考；认真考虑的过程", "The activity of considering something."),
        ],
        "example": "A sudden thought made her turn back.",
    },
    "thunder": {
        "phonetic": "ˈθʌndə",
        "senses": [
            ("n", "雷声；闪电使空气迅速膨胀而产生的响声", "The rumbling sound that follows lightning."),
        ],
        "example": "We heard thunder beyond the hills.",
    },
    "time": {
        "phonetic": "taɪm",
        "senses": [
            ("n", "时间；衡量事件持续和先后的量", "The dimension used to measure duration and sequence."),
            ("n", "次数；某事发生的一回", "An occasion on which something happens."),
        ],
        "example": "We have time for one more question.",
    },
    "tin": {
        "phonetic": "tɪn",
        "senses": [
            ("n", "罐头盒；用来保存食物的金属容器", "A metal container for storing food."),
            ("n", "锡；一种银白色金属元素", "A soft silvery metal used in alloys and coatings."),
        ],
        "example": "I opened a tin of tomatoes.",
    },
    "top": {
        "phonetic": "tɒp",
        "senses": [
            ("n", "顶部；某物最高的部分或表面", "The highest point or upper surface."),
            ("adj", "最好的；排名最高的", "Highest in rank or quality."),
        ],
        "example": "Write your address at the top of the page.",
    },
    "touch": {
        "phonetic": "tʌtʃ",
        "senses": [
            ("n", "触碰；用手或身体轻轻接触", "An act of gentle physical contact."),
            ("v", "触摸；使身体或物体与另一物相接", "Make physical contact with something."),
        ],
        "example": "The lamp switches on at a touch.",
    },
    "trade": {
        "phonetic": "treɪd",
        "senses": [
            ("n", "贸易、交易；商品或服务的买卖活动", "The buying and selling of goods or services."),
            ("n", "手艺、行业；需要专门训练的职业", "A skilled occupation requiring training."),
            ("v", "买卖、交换；进行贸易", "Buy, sell, or exchange goods."),
        ],
        "example": "The port depends on trade with nearby islands.",
    },
    "transport": {
        "phonetic": "ˈtrænspɔːt, trænˈspɔːt",
        "senses": [
            ("n", "交通运输；运送人或货物的设施和服务", "Services and means for moving people or goods."),
            ("v", "运输；把人或货物运往别处，重音在后", "Carry people or goods from place to place."),
        ],
        "example": "Public transport is cheaper with a monthly pass.",
    },
    "trick": {
        "phonetic": "trɪk",
        "senses": [
            ("n", "诀窍；解决问题的巧妙方法", "A clever way of achieving a result."),
            ("n", "诡计；使人受骗的做法", "An act intended to deceive."),
            ("v", "欺骗；使某人上当", "Deceive someone into doing something."),
        ],
        "example": "The trick is to keep the dough cold.",
    },
    "trouble": {
        "phonetic": "ˈtrʌbəl",
        "senses": [
            ("n", "困难、麻烦；使人费力或担忧的情况", "Difficulty or a situation causing worry."),
        ],
        "example": "We're having trouble opening the file.",
    },
    "turn": {
        "phonetic": "tɜːn",
        "senses": [
            ("n", "轮次；按顺序做某事的机会", "An opportunity to act in sequence."),
            ("v", "转动、转向；改变方向或状态", "Rotate or change direction or condition."),
        ],
        "example": "It's your turn to choose the film.",
    },
    "twist": {
        "phonetic": "twɪst",
        "senses": [
            ("n", "扭动、拧转；围绕轴转动的一下", "A turning movement around an axis."),
            ("v", "扭、拧；使物体旋转变形", "Turn or bend something around itself."),
        ],
        "example": "Give the cap a gentle twist.",
    },
    "unit": {
        "phonetic": "ˈjuːnɪt",
        "senses": [
            ("n", "单位；用于计量的标准量或独立组成部分", "A standard measure or a single component of a whole."),
        ],
        "example": "The metre is a unit of length.",
    },
    "use": {
        "phonetic": "juːs, juːz",
        "senses": [
            ("n", "用途；物品可以发挥的作用", "A purpose that something can serve."),
            ("v", "使用；利用工具或方法达到目的，读作 juːz", "Employ a tool or method for a purpose."),
        ],
        "example": "We found a new use for the old jars.",
    },
    "value": {
        "phonetic": "ˈvæljuː",
        "senses": [
            ("n", "价值；物品的用处、重要性或可交换的金额", "The worth, usefulness, or importance of something."),
            ("v", "珍惜；重视某人或某事", "Regard something as important."),
        ],
        "example": "The map has great value for local historians.",
    },
    "verse": {
        "phonetic": "vɜːs",
        "senses": [
            ("n", "诗节、歌词的一节；诗歌中成组的若干行", "A group of lines in a poem or song."),
        ],
        "example": "We sang the first verse twice.",
    },
    "vessel": {
        "phonetic": "ˈvesəl",
        "senses": [
            ("n", "船舶；用于水上航行、运输的船", "A craft used to travel or carry goods on water."),
            ("n", "容器；盛放液体的器皿", "A container for holding liquids."),
            ("n", "血管；血液流动的管道", "A tube that carries blood."),
        ],
        "example": "A fishing vessel entered the harbour.",
    },
    "view": {
        "phonetic": "vjuː",
        "senses": [
            ("n", "景色、视野；从某处能够看到的景象", "What can be seen from a particular position."),
            ("n", "观点；对某事的看法", "An opinion on a subject."),
            ("v", "观看；审视或看待", "Look at or consider something."),
        ],
        "example": "Our room has a view of the harbour.",
    },
    "voice": {
        "phonetic": "vɔɪs",
        "senses": [
            ("n", "嗓音；人说话或唱歌时发出的声音", "The sound produced when a person speaks or sings."),
        ],
        "example": "I recognized her voice on the phone.",
    },
    "walk": {
        "phonetic": "wɔːk",
        "senses": [
            ("n", "散步、步行；用双脚行走的一段行程", "A journey made on foot."),
            ("v", "步行；用脚一步步前进", "Move forwards on foot."),
        ],
        "example": "Let's go for a walk before dinner.",
    },
    "war": {
        "phonetic": "wɔː",
        "senses": [
            ("n", "战争；国家或武装群体之间持续的冲突", "Armed conflict between states or organized groups."),
        ],
        "example": "The bridge was rebuilt after the war.",
    },
    "wash": {
        "phonetic": "wɒʃ",
        "senses": [
            ("n", "清洗；用水等除去污垢的一次操作", "An act of cleaning with water."),
            ("v", "洗涤；用水或清洁剂去污", "Clean with water or detergent."),
        ],
        "example": "These towels need a wash.",
    },
    "waste": {
        "phonetic": "weɪst",
        "senses": [
            ("n", "废物、垃圾；使用后丢弃的材料", "Material discarded after use."),
            ("v", "浪费；无效地使用时间或资源", "Use time or resources without benefit."),
        ],
        "example": "Food waste goes in the green bin.",
    },
    "water": {
        "phonetic": "ˈwɔːtə",
        "senses": [
            ("n", "水；饮用、清洗等所需的无色透明液体", "The clear liquid used for drinking and washing."),
            ("v", "浇水；为植物补充水分", "Give water to plants."),
        ],
        "example": "Fill the bottle with cold water.",
    },
    "wave": {
        "phonetic": "weɪv",
        "senses": [
            ("n", "波浪；在水面传播的起伏", "A moving ridge on the surface of water."),
            ("v", "挥手；来回摆动以示意", "Move a hand back and forth as a signal."),
        ],
        "example": "A wave washed over my shoes.",
    },
    "wax": {
        "phonetic": "wæks",
        "senses": [
            ("n", "蜡；可受热熔化、用于制烛或上光的物质", "A substance that melts with heat and is used in candles or polish."),
        ],
        "example": "Candle wax dripped onto the cloth.",
    },
    "way": {
        "phonetic": "weɪ",
        "senses": [
            ("n", "路线、方向；到达某处所走的路径", "A route leading to a destination."),
            ("n", "方法；做某事的方式", "A method of doing something."),
        ],
        "example": "Could you show me the way to the pier?",
    },
    "weather": {
        "phonetic": "ˈweðə",
        "senses": [
            ("n", "天气；某时某地的气温、风雨等大气状况", "Atmospheric conditions at a particular place and time."),
        ],
        "example": "The weather cleared just before lunch.",
    },
    "week": {
        "phonetic": "wiːk",
        "senses": [
            ("n", "星期、周；连续七天的时间单位", "A period of seven consecutive days."),
        ],
        "example": "The repair will take about a week.",
    },
    "weight": {
        "phonetic": "weɪt",
        "senses": [
            ("n", "重量、体重；物体或身体的轻重程度", "How heavy an object or person is."),
        ],
        "example": "Check the weight of your luggage before leaving.",
    },
    "wind": {
        "phonetic": "wɪnd",
        "senses": [
            ("n", "风；空气相对于地面的流动", "Air moving outdoors."),
        ],
        "example": "A cold wind rattled the windows.",
    },
    "wine": {
        "phonetic": "waɪn",
        "senses": [
            ("n", "葡萄酒；通常由葡萄汁发酵制成的酒", "An alcoholic drink usually made from fermented grapes."),
        ],
        "example": "They served a local wine with dinner.",
    },
    "winter": {
        "phonetic": "ˈwɪntə",
        "senses": [
            ("n", "冬季；秋去春来之间通常最寒冷的季节", "The cold season between autumn and spring."),
        ],
        "example": "The road often closes in winter.",
    },
    "woman": {
        "phonetic": "ˈwʊmən",
        "senses": [
            ("n", "成年女子；成年的女性", "An adult female person."),
        ],
        "example": "The woman behind the counter knew my name.",
    },
    "wood": {
        "phonetic": "wʊd",
        "senses": [
            ("n", "木材；树干和树枝的坚硬组织", "The hard material that forms tree trunks and branches."),
            ("n", "树林；一片长有树木的地方", "An area covered with trees."),
        ],
        "example": "The table is made from reclaimed wood.",
    },
    "wool": {
        "phonetic": "wʊl",
        "senses": [
            ("n", "羊毛、毛线；绵羊等动物的纤维及其纺织材料", "Fibre from sheep or similar animals, used for yarn and cloth."),
        ],
        "example": "This blanket is woven from local wool.",
    },
    "word": {
        "phonetic": "wɜːd",
        "senses": [
            ("n", "词、单词；有意义、可独立使用的语言单位", "A unit of language carrying meaning."),
        ],
        "example": "Underline any word you don't recognize.",
    },
    "work": {
        "phonetic": "wɜːk",
        "senses": [
            ("n", "工作；为完成任务所付的劳动，通常不可数", "Effort or activity directed towards a task."),
            ("v", "工作；发挥作用或正常运转", "Perform a job or function successfully."),
        ],
        "example": "There's still some work to do before lunch.",
    },
    "wound": {
        "phonetic": "wuːnd",
        "senses": [
            ("n", "伤口；皮肤或组织破损形成的创伤", "An injury that breaks skin or underlying tissue."),
            ("v", "使受伤；伤害身体或感情", "Injure someone's body or feelings."),
        ],
        "example": "The nurse cleaned the wound carefully.",
    },
    "writing": {
        "phonetic": "ˈraɪtɪŋ",
        "senses": [
            ("n", "写作；用书面文字表达内容的活动或作品", "The activity or product of expressing ideas in written words."),
        ],
        "example": "Her writing became clearer with practice.",
    },
    "year": {
        "phonetic": "jɪə",
        "senses": [
            ("n", "年；由十二个月构成的日历单位", "A calendar period of twelve months."),
        ],
        "example": "The house stood empty for a year.",
    },
    # 具象实物
    "angle": {
        "phonetic": "ˈæŋɡəl",
        "senses": [
            ("n", "角、角度；两条线或两个平面之间的张开程度", "The opening between two lines or surfaces that meet."),
        ],
        "example": "Hold the brush at a slight angle.",
    },
    "ant": {
        "phonetic": "ænt",
        "senses": [
            ("n", "蚂蚁；通常群居并分工生活的小型昆虫", "A small social insect that lives in a colony."),
        ],
        "example": "An ant carried a crumb across the step.",
    },
    "apple": {
        "phonetic": "ˈæpəl",
        "senses": [
            ("n", "苹果；苹果树结的、通常可连皮食用的果实", "A firm, round fruit with a core containing seeds."),
        ],
        "example": "I sliced an apple into my porridge.",
    },
    "arch": {
        "phonetic": "ɑːtʃ",
        "senses": [
            ("n", "拱、拱门；上部呈弧形并横跨空间的结构", "A curved structure spanning an opening."),
        ],
        "example": "We sheltered from the rain under a stone arch.",
    },
    "arm": {
        "phonetic": "ɑːm",
        "senses": [
            ("n", "手臂；从肩到腕的上肢部分", "The upper limb between shoulder and wrist."),
        ],
        "example": "She carried the folders under one arm.",
    },
    "army": {
        "phonetic": "ˈɑːmi",
        "senses": [
            ("n", "陆军；主要在陆地行动的武装部队", "The branch of a country's armed forces that operates on land."),
        ],
        "example": "My grandfather served in the army.",
    },
    "baby": {
        "phonetic": "ˈbeɪbi",
        "senses": [
            ("n", "婴儿；刚出生或年龄很小的孩子", "A very young child."),
        ],
        "example": "The baby fell asleep on the bus.",
    },
    "bag": {
        "phonetic": "bæɡ",
        "senses": [
            ("n", "袋、包；用来盛装和携带物品的容器", "A flexible container for carrying things."),
        ],
        "example": "Pack a spare shirt in your bag.",
    },
    "ball": {
        "phonetic": "bɔːl",
        "senses": [
            ("n", "球；用于游戏或运动的圆形物体", "A round object thrown, kicked, or hit in games."),
            ("n", "舞会；正式的大型跳舞聚会", "A formal social gathering for dancing."),
        ],
        "example": "The ball rolled under the car.",
    },
    "band": {
        "phonetic": "bænd",
        "senses": [
            ("n", "乐队；一起演奏音乐的一组人", "A group of musicians who perform together."),
            ("n", "带、箍；环绕物体的一条材料", "A strip of material encircling something."),
        ],
        "example": "A local band played at the market.",
    },
    "basin": {
        "phonetic": "ˈbeɪsən",
        "senses": [
            ("n", "盆、洗脸池；盛水洗涤用的宽口容器", "A broad bowl or sink used for washing."),
        ],
        "example": "Fill the basin with warm water.",
    },
    "basket": {
        "phonetic": "ˈbɑːskɪt",
        "senses": [
            ("n", "篮子；常由枝条等编织、用于盛物的容器", "A container often woven from strips or fibres."),
        ],
        "example": "Put the clean towels in the basket.",
    },
    "bath": {
        "phonetic": "bɑːθ",
        "senses": [
            ("n", "沐浴、泡澡；坐入盛水浴缸洗澡的活动", "An occasion of washing in a tub of water."),
            ("n", "浴缸；供人浸浴的容器", "A tub used for bathing."),
        ],
        "example": "A hot bath eased my aching legs.",
    },
    "bed": {
        "phonetic": "bed",
        "senses": [
            ("n", "床；睡眠或休息用的家具", "Furniture designed for sleeping."),
            ("n", "苗床、花坛；供植物生长的一块土地", "A prepared area of ground for plants."),
        ],
        "example": "I left the clean sheets on the bed.",
    },
    "bee": {
        "phonetic": "biː",
        "senses": [
            ("n", "蜜蜂；采集花粉和花蜜、帮助授粉的昆虫", "A pollinating insect that gathers nectar or pollen."),
        ],
        "example": "A bee settled on the lavender.",
    },
    "bell": {
        "phonetic": "bel",
        "senses": [
            ("n", "钟、铃；敲击后能发出响声的器具", "An instrument that rings when struck."),
        ],
        "example": "Ring the bell if the desk is empty.",
    },
    "berry": {
        "phonetic": "ˈberi",
        "senses": [
            ("n", "浆果；常指小而多汁、可成丛生长的果实", "A small fleshy fruit such as a blueberry."),
        ],
        "example": "A ripe berry stained my fingertips.",
    },
    "bird": {
        "phonetic": "bɜːd",
        "senses": [
            ("n", "鸟；有羽毛、喙和翅膀的脊椎动物", "An animal with feathers, a beak, and wings."),
        ],
        "example": "A bird built its nest above our door.",
    },
    "blade": {
        "phonetic": "bleɪd",
        "senses": [
            ("n", "刀刃、刀片；工具上用于切割的锋利部分", "The cutting part of a knife or tool."),
            ("n", "叶片；草叶或机器上扁平的旋转片", "A narrow leaf or a flat part of a rotating machine."),
        ],
        "example": "Replace the blade when it gets blunt.",
    },
    "board": {
        "phonetic": "bɔːd",
        "senses": [
            ("n", "木板、板子；切成平整形状的一块硬质材料", "A flat, rigid piece of wood or other material."),
            ("n", "董事会；负责管理的委员会", "A group overseeing an organization."),
            ("v", "登上；进入交通工具", "Get onto a train, ship, or aircraft."),
        ],
        "example": "Slice the bread on a wooden board.",
    },
    "boat": {
        "phonetic": "bəʊt",
        "senses": [
            ("n", "小船；在水面航行或停泊的交通工具", "A small craft used for travel on water."),
        ],
        "example": "We hired a boat to cross the lake.",
    },
    "bone": {
        "phonetic": "bəʊn",
        "senses": [
            ("n", "骨、骨头；构成人和动物骨架的坚硬组织", "A hard part of the skeleton."),
        ],
        "example": "The scan showed a broken bone in her wrist.",
    },
    "book": {
        "phonetic": "bʊk",
        "senses": [
            ("n", "书；装订成册或以电子形式阅读的作品", "A written work read in print or electronic form."),
            ("v", "预订；提前安排座位、房间等", "Reserve a seat, room, or service."),
        ],
        "example": "I borrowed a book about garden birds.",
    },
    "boot": {
        "phonetic": "buːt",
        "senses": [
            ("n", "靴子；包住脚踝或小腿的鞋", "Footwear covering the foot and ankle or lower leg."),
            ("n", "汽车后备厢；英式英语中放行李的空间", "The luggage compartment of a car in British English."),
        ],
        "example": "Mud clung to the sole of my boot.",
    },
    "bottle": {
        "phonetic": "ˈbɒtəl",
        "senses": [
            ("n", "瓶子；通常有窄颈、可盛装液体的容器", "A container with a narrow neck, usually for liquids."),
        ],
        "example": "Refill your bottle at the fountain.",
    },
    "box": {
        "phonetic": "bɒks",
        "senses": [
            ("n", "盒、箱；有一定形状、用来储物的容器", "A rigid container for storing or carrying things."),
        ],
        "example": "The spare cables are in a box under my desk.",
    },
    "boy": {
        "phonetic": "bɔɪ",
        "senses": [
            ("n", "男孩；尚未成年的男性儿童或少年", "A male child or adolescent."),
        ],
        "example": "The boy next door walks our dog.",
    },
    "brain": {
        "phonetic": "breɪn",
        "senses": [
            ("n", "脑、大脑；控制思考、感觉及许多身体活动的器官", "The organ that coordinates thought, sensation, and body functions."),
        ],
        "example": "Sleep gives the brain time to process new information.",
    },
    "brake": {
        "phonetic": "breɪk",
        "senses": [
            ("n", "刹车、制动器；使车辆减速或停下的装置", "A device that slows or stops a vehicle."),
            ("v", "刹车；操作制动器使车辆减速", "Use the brakes to slow down."),
        ],
        "example": "The rear brake needs adjusting.",
    },
    "branch": {
        "phonetic": "brɑːntʃ",
        "senses": [
            ("n", "树枝；从树干或较粗枝条分出的部分", "A woody limb growing from a tree."),
            ("n", "分店、分支机构；较大组织的地方部门", "A local division of an organization."),
        ],
        "example": "A low branch brushed my hat.",
    },
    "brick": {
        "phonetic": "brɪk",
        "senses": [
            ("n", "砖；砌墙或铺地用的长方形硬质建材", "A rectangular building block often made of fired clay."),
        ],
        "example": "One brick has come loose near the gate.",
    },
    "bridge": {
        "phonetic": "brɪdʒ",
        "senses": [
            ("n", "桥梁；架在河流或道路上方以便通行的结构", "A structure carrying a route over an obstacle."),
            ("v", "弥合、连接；缩小差距", "Connect two sides or reduce a gap."),
        ],
        "example": "Cross the bridge and turn left at the mill.",
    },
    "brush": {
        "phonetic": "brʌʃ",
        "senses": [
            ("n", "刷子、画笔；带有刷毛以清扫、涂抹的工具", "A tool with bristles for cleaning or applying colour."),
            ("v", "刷、轻拂；用刷子清理或轻轻擦过", "Clean with bristles or touch lightly in passing."),
        ],
        "example": "Use a small brush for the corners.",
    },
    "bucket": {
        "phonetic": "ˈbʌkɪt",
        "senses": [
            ("n", "水桶；通常有提手、可装液体的敞口容器", "An open container with a handle for carrying liquids."),
        ],
        "example": "We put a bucket under the leak.",
    },
    "bulb": {
        "phonetic": "bʌlb",
        "senses": [
            ("n", "灯泡；安装在灯具上发光的部件", "The replaceable light-producing part of a lamp."),
            ("n", "鳞茎；可长出新植株的地下贮藏器官", "An underground plant organ that stores food."),
        ],
        "example": "The bulb in the hall needs replacing.",
    },
    "button": {
        "phonetic": "ˈbʌtən",
        "senses": [
            ("n", "纽扣；穿过扣眼以固定衣物的小配件", "A small fastener passed through a hole in clothing."),
            ("n", "按钮；按下以控制设备或界面的部件", "A control pressed to trigger an action."),
        ],
        "example": "A button came off my coat.",
    },
    "cake": {
        "phonetic": "keɪk",
        "senses": [
            ("n", "蛋糕；由面粉等烘烤制成的甜点", "A sweet baked food often made with flour, sugar, and eggs."),
        ],
        "example": "Save a slice of cake for Mum.",
    },
    "camera": {
        "phonetic": "ˈkæmərə",
        "senses": [
            ("n", "照相机、摄像机；记录静态或动态图像的设备", "A device used to capture still or moving images."),
        ],
        "example": "The camera fits in my coat pocket.",
    },
    "card": {
        "phonetic": "kɑːd",
        "senses": [
            ("n", "卡片；写有信息或用于支付、识别的小片材料", "A small flat item used for messages, payment, or identification."),
        ],
        "example": "Tap your card against the reader.",
    },
    "cart": {
        "phonetic": "kɑːt",
        "senses": [
            ("n", "手推车、运货车；用轮子运载物品的小车", "A wheeled vehicle for moving loads."),
        ],
        "example": "We loaded the boxes onto a cart.",
    },
    "carriage": {
        "phonetic": "ˈkærɪdʒ",
        "senses": [
            ("n", "车厢；火车上供乘客乘坐的一节", "A passenger coach on a train."),
            ("n", "马车；由马牵引的载人车辆", "A horse-drawn passenger vehicle."),
        ],
        "example": "The quiet carriage is at the front.",
    },
    "cat": {
        "phonetic": "kæt",
        "senses": [
            ("n", "猫；常作为宠物饲养的小型猫科动物", "A small feline often kept as a pet."),
        ],
        "example": "The cat curled up on my jacket.",
    },
    "chain": {
        "phonetic": "tʃeɪn",
        "senses": [
            ("n", "链条；由相扣的环组成的长条", "A length of connected links, usually metal."),
            ("n", "连锁；同属一家企业的一组店铺", "A group of shops under common ownership."),
        ],
        "example": "Oil the chain before riding the bike.",
    },
    "cheese": {
        "phonetic": "tʃiːz",
        "senses": [
            ("n", "奶酪；用凝结并加工的乳汁制成的食品", "Food made by separating and processing milk curds."),
        ],
        "example": "Grate some cheese over the pasta.",
    },
    "chest": {
        "phonetic": "tʃest",
        "senses": [
            ("n", "胸部；身体前方颈部与腹部之间的区域", "The front of the body between neck and abdomen."),
            ("n", "箱柜；常带盖的大储物箱", "A large box used for storage."),
        ],
        "example": "Hold the book against your chest.",
    },
    "chin": {
        "phonetic": "tʃɪn",
        "senses": [
            ("n", "下巴；人的下唇以下、下颌前端的部分", "The part of the face below the lower lip."),
        ],
        "example": "He rested his chin on his hand.",
    },
    "church": {
        "phonetic": "tʃɜːtʃ",
        "senses": [
            ("n", "教堂；基督徒聚会和礼拜的场所", "A building where Christians gather to worship."),
        ],
        "example": "The church bells ring at noon.",
    },
    "circle": {
        "phonetic": "ˈsɜːkəl",
        "senses": [
            ("n", "圆、圆圈；到中心距离相等的点组成的平面曲线", "A round curve whose points are equally distant from its centre."),
            ("v", "圈出；绕着某物移动", "Mark with a ring or move around."),
        ],
        "example": "Draw a circle around the correct answer.",
    },
    "clock": {
        "phonetic": "klɒk",
        "senses": [
            ("n", "钟；显示时间的装置，通常放置或悬挂使用", "A device that displays the time."),
        ],
        "example": "The kitchen clock runs five minutes fast.",
    },
    "cloud": {
        "phonetic": "klaʊd",
        "senses": [
            ("n", "云；空中由微小水滴或冰晶聚成的可见团块", "A visible mass of water droplets or ice crystals in the sky."),
        ],
        "example": "A cloud moved across the sun.",
    },
    "coat": {
        "phonetic": "kəʊt",
        "senses": [
            ("n", "外套、大衣；穿在其他衣物外层的服装", "An outer garment worn for warmth or protection."),
            ("n", "涂层；涂在表面的一层材料", "A layer of paint or another covering."),
        ],
        "example": "Hang your coat by the entrance.",
    },
    "collar": {
        "phonetic": "ˈkɒlə",
        "senses": [
            ("n", "衣领；上衣围绕颈部的部分", "The part of a garment around the neck."),
            ("n", "项圈；套在动物颈部的带子", "A band worn around an animal's neck."),
        ],
        "example": "Turn your collar up against the wind.",
    },
    "comb": {
        "phonetic": "kəʊm",
        "senses": [
            ("n", "梳子；带排列细齿、用于整理头发的工具", "A toothed tool used to arrange hair."),
            ("v", "梳理；用梳子整理", "Draw a comb through hair."),
        ],
        "example": "There's a comb in the bathroom drawer.",
    },
    "cord": {
        "phonetic": "kɔːd",
        "senses": [
            ("n", "细绳、软线；用来系物或给电器供电的线", "A strong string or flexible electrical lead."),
        ],
        "example": "Pull the cord to raise the blind.",
    },
    "cow": {
        "phonetic": "kaʊ",
        "senses": [
            ("n", "母牛；成年的雌性家牛", "An adult female bovine animal."),
        ],
        "example": "A cow grazed beside the farm gate.",
    },
    "cup": {
        "phonetic": "kʌp",
        "senses": [
            ("n", "杯子；通常有柄、供饮用的小容器", "A small drinking vessel, often with a handle."),
        ],
        "example": "Warm the cup before pouring the tea.",
    },
    "curtain": {
        "phonetic": "ˈkɜːtən",
        "senses": [
            ("n", "窗帘、幕布；悬挂以遮光或隔开空间的织物", "Hanging fabric used to block light or screen an area."),
        ],
        "example": "Draw the curtain before turning on the projector.",
    },
    "cushion": {
        "phonetic": "ˈkʊʃən",
        "senses": [
            ("n", "靠垫、坐垫；填充柔软材料用于承托的垫子", "A soft pad used for comfort or support."),
        ],
        "example": "Put a cushion behind your lower back.",
    },
    "dog": {
        "phonetic": "dɒɡ",
        "senses": [
            ("n", "狗；常被饲养为宠物或工作伙伴的犬类", "A domesticated canine kept as a companion or working animal."),
        ],
        "example": "Our dog waits by the gate every evening.",
    },
    "door": {
        "phonetic": "dɔː",
        "senses": [
            ("n", "门；可开合以控制进出建筑或房间的板状结构", "A movable barrier closing an entrance."),
        ],
        "example": "The front door sticks in wet weather.",
    },
    "drain": {
        "phonetic": "dreɪn",
        "senses": [
            ("n", "排水口、排水管；让废水流走的通道", "An outlet or pipe that carries water away."),
            ("v", "排水、沥干；让液体流出", "Let liquid flow out or away."),
        ],
        "example": "Leaves blocked the drain outside.",
    },
    "drawer": {
        "phonetic": "drɔː",
        "senses": [
            ("n", "抽屉；可从家具中拉出的储物格", "A sliding storage compartment in furniture."),
        ],
        "example": "The scissors are in the top drawer.",
    },
    "dress": {
        "phonetic": "dres",
        "senses": [
            ("n", "连衣裙；上衣和裙身连为一体的服装", "A one-piece garment with a skirt."),
            ("v", "穿衣；给自己或别人穿上衣服", "Put clothes on oneself or another person."),
        ],
        "example": "She wore a linen dress to the picnic.",
    },
    "drop": {
        "phonetic": "drɒp",
        "senses": [
            ("n", "滴；液体形成的一小团", "A small rounded quantity of liquid."),
            ("v", "落下；使某物掉下或使数量下降", "Fall, let fall, or reduce."),
        ],
        "example": "A drop of ink landed on the page.",
    },
    "ear": {
        "phonetic": "ɪə",
        "senses": [
            ("n", "耳朵；用来接收声音的感觉器官", "The organ used for hearing."),
        ],
        "example": "She held the shell to her ear.",
    },
    "egg": {
        "phonetic": "eɡ",
        "senses": [
            ("n", "蛋、卵；鸟等动物产下的生殖结构，常指鸡蛋", "A reproductive structure laid by birds and other animals."),
        ],
        "example": "Crack the egg into a clean bowl.",
    },
    "engine": {
        "phonetic": "ˈendʒɪn",
        "senses": [
            ("n", "发动机、引擎；把能量转化为机械动力的装置", "A machine converting energy into mechanical power."),
        ],
        "example": "The engine started on the second try.",
    },
    "eye": {
        "phonetic": "aɪ",
        "senses": [
            ("n", "眼睛；人和动物用来感知光线的器官", "The organ that detects light and enables sight."),
        ],
        "example": "Dust got into my left eye.",
    },
    "face": {
        "phonetic": "feɪs",
        "senses": [
            ("n", "脸、面部；头部前方有眼鼻口的部分", "The front of the head bearing the eyes, nose, and mouth."),
            ("v", "面向；面对困难或情况", "Turn towards or deal with a situation."),
        ],
        "example": "I recognized her face in the photograph.",
    },
    "farm": {
        "phonetic": "fɑːm",
        "senses": [
            ("n", "农场；种植作物或饲养牲畜的土地和设施", "Land and buildings used to grow crops or raise animals."),
        ],
        "example": "The farm supplies eggs to local shops.",
    },
    "feather": {
        "phonetic": "ˈfeðə",
        "senses": [
            ("n", "羽毛；覆盖鸟体、帮助飞行或保暖的结构", "One of the light structures covering a bird."),
        ],
        "example": "A white feather floated onto the water.",
    },
    "finger": {
        "phonetic": "ˈfɪŋɡə",
        "senses": [
            ("n", "手指；手上可弯曲以触摸或抓握的部分", "One of the jointed digits of the hand."),
        ],
        "example": "I caught my finger in the zip.",
    },
    "fish": {
        "phonetic": "fɪʃ",
        "senses": [
            ("n", "鱼；通常用鳃呼吸、生活在水中的脊椎动物", "An aquatic vertebrate that usually breathes through gills."),
            ("v", "捕鱼、钓鱼；设法捕捉鱼", "Try to catch fish."),
        ],
        "example": "A silver fish darted under the boat.",
    },
    "flag": {
        "phonetic": "flæɡ",
        "senses": [
            ("n", "旗帜；用颜色或图案代表国家、团体等的布片", "A piece of fabric used as an emblem or signal."),
        ],
        "example": "The flag above the station hung still.",
    },
    "floor": {
        "phonetic": "flɔː",
        "senses": [
            ("n", "地板、地面；房间内供人行走的底面", "The surface you stand on inside a room."),
            ("n", "楼层；建筑物中的一层", "One level of a building."),
        ],
        "example": "Wipe the floor before anyone slips.",
    },
    "fly": {
        "phonetic": "flaɪ",
        "senses": [
            ("n", "苍蝇；常见的双翅昆虫", "A small insect with one pair of wings."),
            ("v", "飞行；乘飞机旅行", "Move through the air or travel by aircraft."),
        ],
        "example": "A fly landed on the rim of my cup.",
    },
    "foot": {
        "phonetic": "fʊt",
        "senses": [
            ("n", "脚；腿下端承重并协助行走的部分", "The part at the end of the leg used for standing and walking."),
            ("n", "英尺；等于十二英寸的长度单位", "A unit of length equal to twelve inches."),
        ],
        "example": "My left foot slipped off the pedal.",
    },
    "fork": {
        "phonetic": "fɔːk",
        "senses": [
            ("n", "餐叉；有数个尖齿、用于取食的餐具", "An eating utensil with several prongs."),
            ("n", "岔口；道路等分开的地方", "A point where a route divides."),
        ],
        "example": "Beat the egg with a fork.",
    },
    "fowl": {
        "phonetic": "faʊl",
        "senses": [
            ("n", "家禽；为肉或蛋而饲养的鸟类，尤指鸡", "A bird kept for meat or eggs, especially a chicken."),
        ],
        "example": "The farmer keeps fowl in a fenced yard.",
    },
    "frame": {
        "phonetic": "freɪm",
        "senses": [
            ("n", "框架；围住或支撑物体的结构", "A rigid structure supporting or surrounding something."),
            ("v", "给……装框；用特定方式表述", "Put in a frame or express in a chosen way."),
        ],
        "example": "The picture slipped out of its frame.",
    },
    "garden": {
        "phonetic": "ˈɡɑːdən",
        "senses": [
            ("n", "花园、菜园；供种植观赏或食用植物的地块", "An area cultivated for flowers, vegetables, or leisure."),
        ],
        "example": "We grow herbs in the garden.",
    },
    "girl": {
        "phonetic": "ɡɜːl",
        "senses": [
            ("n", "女孩；尚未成年的女性儿童或少年", "A female child or adolescent."),
        ],
        "example": "The girl in the blue coat found my keys.",
    },
    "glove": {
        "phonetic": "ɡlʌv",
        "senses": [
            ("n", "手套；通常分别包住手指以保暖或保护的衣物", "A covering for the hand, usually with separate fingers."),
        ],
        "example": "I dropped one glove on the platform.",
    },
    "goat": {
        "phonetic": "ɡəʊt",
        "senses": [
            ("n", "山羊；常有角、可饲养取奶的哺乳动物", "A hoofed animal often raised for milk or meat."),
        ],
        "example": "A goat stood on the low stone wall.",
    },
    "gun": {
        "phonetic": "ɡʌn",
        "senses": [
            ("n", "枪、炮；发射弹丸的器械", "A device designed to fire a projectile."),
        ],
        "example": "The museum displays a signal gun from the old harbour.",
    },
    "hair": {
        "phonetic": "heə",
        "senses": [
            ("n", "毛发、头发；从皮肤生长出的细丝", "Fine strands growing from the skin, especially on the head."),
        ],
        "example": "Tie your hair back before cooking.",
    },
    "hammer": {
        "phonetic": "ˈhæmə",
        "senses": [
            ("n", "锤子；带柄和硬质锤头的敲击工具", "A hand tool with a heavy head for striking."),
            ("v", "锤打；反复用力敲击", "Strike repeatedly with force."),
        ],
        "example": "Use a hammer to tap the peg into place.",
    },
    "hand": {
        "phonetic": "hænd",
        "senses": [
            ("n", "手；手腕以下用于抓握的部分", "The part beyond the wrist used for grasping."),
            ("v", "递给；用手交给某人", "Pass something to another person."),
        ],
        "example": "Raise your hand if you need a copy.",
    },
    "hat": {
        "phonetic": "hæt",
        "senses": [
            ("n", "帽子；戴在头上保暖、遮阳或装饰的物品", "A head covering worn for protection or decoration."),
        ],
        "example": "A gust of wind blew my hat away.",
    },
    "head": {
        "phonetic": "hed",
        "senses": [
            ("n", "头部；包含脑和主要感觉器官的身体部分", "The body part containing the brain and main sense organs."),
            ("n", "负责人；组织或部门的领导者", "The person in charge of a group."),
            ("v", "前往；朝某方向行进", "Travel in a particular direction."),
        ],
        "example": "Mind your head on the low doorway.",
    },
    "heart": {
        "phonetic": "hɑːt",
        "senses": [
            ("n", "心脏；推动血液在身体内循环的器官", "The muscular organ that pumps blood around the body."),
            ("n", "中心；事物最核心的部分", "The central or essential part."),
        ],
        "example": "My heart beat faster as I climbed the stairs.",
    },
    "hook": {
        "phonetic": "hʊk",
        "senses": [
            ("n", "钩子；一端弯曲以便悬挂或扣住物体的器具", "A curved piece used for hanging or catching things."),
        ],
        "example": "Hang the towel on the hook by the sink.",
    },
    "horn": {
        "phonetic": "hɔːn",
        "senses": [
            ("n", "角；牛羊等动物头上坚硬的突出物", "A hard projection growing from an animal's head."),
            ("n", "喇叭；车辆上发出警示声的装置", "A device used to sound a warning."),
        ],
        "example": "The goat had a chip in one horn.",
    },
    "horse": {
        "phonetic": "hɔːs",
        "senses": [
            ("n", "马；可骑乘或拉车的大型有蹄哺乳动物", "A large hoofed animal used for riding or pulling loads."),
        ],
        "example": "The horse slowed to a walk near the gate.",
    },
    "hospital": {
        "phonetic": "ˈhɒspɪtəl",
        "senses": [
            ("n", "医院；为病人提供诊断、治疗及护理的机构", "An institution providing medical treatment and nursing care."),
        ],
        "example": "The bus stops opposite the hospital.",
    },
    "house": {
        "phonetic": "haʊs, haʊz",
        "senses": [
            ("n", "房屋、住宅；供人居住的独立建筑", "A building used as a home."),
            ("v", "容纳、安置；为人或物提供空间，读作 haʊz", "Provide space or accommodation."),
        ],
        "example": "The house at the corner has a red door.",
    },
    "island": {
        "phonetic": "ˈaɪlənd",
        "senses": [
            ("n", "岛屿；四面被水环绕的陆地", "An area of land surrounded by water."),
        ],
        "example": "A ferry connects the island to the mainland.",
    },
    "jewel": {
        "phonetic": "ˈdʒuːəl",
        "senses": [
            ("n", "宝石；经切割或镶嵌用来装饰的珍贵石头", "A precious stone used for ornament."),
        ],
        "example": "A blue jewel was set into the silver ring.",
    },
    "kettle": {
        "phonetic": "ˈketəl",
        "senses": [
            ("n", "水壶；专门用来烧水的有嘴容器", "A vessel or appliance for boiling water."),
        ],
        "example": "I'll put the kettle on while you unpack.",
    },
    "key": {
        "phonetic": "kiː",
        "senses": [
            ("n", "钥匙；与锁匹配以开锁或锁闭的物件", "An object shaped to open or fasten a lock."),
            ("n", "键；键盘或乐器上按动的部件", "A control pressed on a keyboard or instrument."),
            ("adj", "关键的；起决定作用的", "Essential to a result or decision."),
        ],
        "example": "Leave the spare key with our neighbour.",
    },
    "knee": {
        "phonetic": "niː",
        "senses": [
            ("n", "膝盖；连接大腿和小腿、可弯曲的关节", "The joint connecting the thigh and lower leg."),
        ],
        "example": "Bend your knee slowly.",
    },
    "knife": {
        "phonetic": "naɪf",
        "senses": [
            ("n", "刀；带柄和锋利刀刃的切割工具", "A cutting tool with a blade and handle."),
        ],
        "example": "Use a sharp knife to slice the tomatoes.",
    },
    "knot": {
        "phonetic": "nɒt",
        "senses": [
            ("n", "绳结；绳线相绕并拉紧形成的结", "A fastening made by looping and tightening cord."),
        ],
        "example": "Tie a knot at the end of the thread.",
    },
    "leaf": {
        "phonetic": "liːf",
        "senses": [
            ("n", "叶、叶片；植物常用于光合作用的扁平器官", "A plant organ, often flat and green, that captures light."),
        ],
        "example": "A yellow leaf floated past the bridge.",
    },
    "leg": {
        "phonetic": "leɡ",
        "senses": [
            ("n", "腿；支撑身体并用于行走的肢体", "A limb used for standing or moving."),
            ("n", "支腿；家具的支撑部分", "A support beneath a piece of furniture."),
        ],
        "example": "I stretched each leg after the ride.",
    },
    "library": {
        "phonetic": "ˈlaɪbrəri",
        "senses": [
            ("n", "图书馆；收藏图书等资料供人借阅的机构或场所", "A place or service providing books and other resources to readers."),
        ],
        "example": "I renewed the book at the library.",
    },
    "line": {
        "phonetic": "laɪn",
        "senses": [
            ("n", "线、线条；连接各点或标示边界的细长痕迹", "A narrow mark connecting points or defining an edge."),
            ("n", "一行、一列；连续排列的人、物或文字", "A row of people, objects, or words."),
        ],
        "example": "Draw a line under the heading.",
    },
    "lip": {
        "phonetic": "lɪp",
        "senses": [
            ("n", "嘴唇；围绕嘴部开口的两片柔软组织之一", "Either soft edge forming the opening of the mouth."),
        ],
        "example": "She bit her lip to stop herself laughing.",
    },
    "lock": {
        "phonetic": "lɒk",
        "senses": [
            ("n", "锁；必须用钥匙、密码等才能开启的装置", "A fastening opened with a key, code, or similar means."),
            ("v", "锁上；使门或物品无法随意打开", "Secure something with a lock."),
        ],
        "example": "The key turned smoothly in the lock.",
    },
    "map": {
        "phonetic": "mæp",
        "senses": [
            ("n", "地图；用图形标示地理区域与路线的资料", "A representation of an area and its features."),
        ],
        "example": "The map shows a path beside the river.",
    },
    "match": {
        "phonetic": "mætʃ",
        "senses": [
            ("n", "火柴；摩擦后可点燃的小棒", "A short stick tipped with material that ignites when struck."),
            ("n", "比赛；两方竞争的体育活动", "A contest between players or teams."),
            ("v", "相配、匹配；在特征上相符", "Go well together or correspond in character."),
        ],
        "example": "He struck a match to light the candle.",
    },
    "monkey": {
        "phonetic": "ˈmʌŋki",
        "senses": [
            ("n", "猴；多善攀爬、常有长尾的灵长类动物", "A primate, often with a tail, that typically climbs well."),
        ],
        "example": "A monkey swung down to a lower branch.",
    },
    "moon": {
        "phonetic": "muːn",
        "senses": [
            ("n", "月亮；绕地球运行的天然卫星", "The natural satellite that orbits the earth."),
        ],
        "example": "The moon rose above the rooftops.",
    },
    "mouth": {
        "phonetic": "maʊθ",
        "senses": [
            ("n", "嘴、口；用来进食或说话的身体开口", "The opening used for eating and speaking."),
            ("n", "河口；河流进入海洋或湖泊之处", "The place where a river enters a larger body of water."),
        ],
        "example": "Cover your mouth when you cough.",
    },
    "muscle": {
        "phonetic": "ˈmʌsəl",
        "senses": [
            ("n", "肌肉；能收缩以产生运动的身体组织", "Body tissue that contracts to produce movement."),
        ],
        "example": "I pulled a muscle in my shoulder.",
    },
    "nail": {
        "phonetic": "neɪl",
        "senses": [
            ("n", "钉子；敲入材料以连接或固定物品的细金属件", "A pointed metal fastener driven into material."),
            ("n", "指甲、趾甲；指尖或趾尖的硬片", "The hard covering at the tip of a finger or toe."),
        ],
        "example": "Hang the picture on a sturdy nail.",
    },
    "neck": {
        "phonetic": "nek",
        "senses": [
            ("n", "颈、脖子；连接头部与躯干的部分", "The part of the body joining the head to the trunk."),
        ],
        "example": "The scarf kept my neck warm.",
    },
    "needle": {
        "phonetic": "ˈniːdəl",
        "senses": [
            ("n", "针、缝衣针；有尖端与穿线孔的细小工具", "A slender pointed tool with an eye for sewing thread."),
        ],
        "example": "Thread the needle before cutting the fabric.",
    },
    "nerve": {
        "phonetic": "nɜːv",
        "senses": [
            ("n", "神经；在身体各部分之间传递信号的纤维束", "A bundle of fibres carrying signals through the body."),
            ("n", "勇气、胆量；面对压力时行动的能力", "Courage to act despite fear."),
        ],
        "example": "The dentist explained where the nerve ran.",
    },
    "net": {
        "phonetic": "net",
        "senses": [
            ("n", "网；线绳交织成网眼、用于捕捉或拦挡的物品", "A mesh used for catching, screening, or enclosing."),
            ("adj", "净的；扣除成本或费用后的", "Remaining after deductions."),
        ],
        "example": "The fishing net caught on a rock.",
    },
    "nose": {
        "phonetic": "nəʊz",
        "senses": [
            ("n", "鼻子；面部用于呼吸和嗅觉的器官", "The facial organ used for breathing and smelling."),
        ],
        "example": "My nose was cold after the ride.",
    },
    "nut": {
        "phonetic": "nʌt",
        "senses": [
            ("n", "坚果；通常具有硬壳和可食果仁的果实", "A hard-shelled fruit or edible kernel."),
            ("n", "螺母；与螺栓配合紧固的零件", "A threaded fastener that fits a bolt."),
        ],
        "example": "She cracked a nut with a pair of nutcrackers.",
    },
    "office": {
        "phonetic": "ˈɒfɪs",
        "senses": [
            ("n", "办公室；处理日常工作和行政事务的场所", "A place used for professional or administrative work."),
        ],
        "example": "Our office overlooks the station.",
    },
    "orange": {
        "phonetic": "ˈɒrɪndʒ",
        "senses": [
            ("n", "橙子；果皮呈橙色、果肉多汁的柑橘类水果", "A round citrus fruit with a fragrant rind."),
            ("adj", "橙色的；介于红色与黄色之间的", "Having a colour between red and yellow."),
        ],
        "example": "I peeled an orange for the journey.",
    },
    "oven": {
        "phonetic": "ˈʌvən",
        "senses": [
            ("n", "烤箱；在封闭空间内加热以烘烤食物的设备", "An enclosed appliance for baking or roasting."),
        ],
        "example": "Heat the oven before mixing the batter.",
    },
    "parcel": {
        "phonetic": "ˈpɑːsəl",
        "senses": [
            ("n", "包裹；包装好以便寄送的物品", "An item wrapped or boxed for delivery."),
        ],
        "example": "The parcel was too wide for the letterbox.",
    },
    "pen": {
        "phonetic": "pen",
        "senses": [
            ("n", "笔；利用墨水在纸上书写的工具", "An instrument that writes with ink."),
            ("n", "围栏；圈养动物的小块封闭区域", "A small enclosure for animals."),
        ],
        "example": "Could you sign the form in pen?",
    },
    "pencil": {
        "phonetic": "ˈpensəl",
        "senses": [
            ("n", "铅笔；以石墨等为芯的书写或绘图工具", "A writing or drawing tool with a graphite or coloured core."),
        ],
        "example": "Mark the cutting line in pencil.",
    },
    "picture": {
        "phonetic": "ˈpɪktʃə",
        "senses": [
            ("n", "图画、照片；在平面上呈现的人或事物形象", "A visual image such as a drawing or photograph."),
            ("v", "想象；在脑中形成图像", "Form a mental image of something."),
        ],
        "example": "The picture shows the harbour before the bridge was built.",
    },
    "pig": {
        "phonetic": "pɪɡ",
        "senses": [
            ("n", "猪；常被饲养、鼻吻突出的哺乳动物", "A stout mammal with a snout, often raised on farms."),
        ],
        "example": "A pig was rooting in the mud.",
    },
    "pin": {
        "phonetic": "pɪn",
        "senses": [
            ("n", "大头针、别针；临时固定布料等的细小尖物", "A short pointed fastener used to hold things in place."),
            ("v", "别住、钉住；将物品固定在表面", "Fasten something in position."),
        ],
        "example": "Use a pin to hold the pattern in place.",
    },
    "pipe": {
        "phonetic": "paɪp",
        "senses": [
            ("n", "管道；输送水、气体等的中空管状物", "A hollow tube carrying liquids or gases."),
        ],
        "example": "A pipe under the sink is leaking.",
    },
    "plane": {
        "phonetic": "pleɪn",
        "senses": [
            ("n", "飞机；靠机翼在空中飞行的动力飞行器", "A powered aircraft supported by wings."),
            ("n", "平面；几何中平坦延伸的二维表面", "A flat two-dimensional surface."),
        ],
        "example": "Our plane landed ahead of schedule.",
    },
    "plate": {
        "phonetic": "pleɪt",
        "senses": [
            ("n", "盘子；盛放食物的浅平餐具", "A shallow dish used to serve food."),
            ("n", "板、片；坚硬材料制成的平片", "A flat sheet of rigid material."),
        ],
        "example": "Put a warm plate under the toast.",
    },
    "plough": {
        "phonetic": "plaʊ",
        "senses": [
            ("n", "犁；翻开耕地、为播种作准备的农具", "A farm implement that turns over soil before planting."),
            ("v", "犁地；翻松土壤以备耕作", "Turn over soil in preparation for sowing."),
        ],
        "example": "The farmer hitched the plough to the tractor.",
    },
    "pocket": {
        "phonetic": "ˈpɒkɪt",
        "senses": [
            ("n", "口袋；缝在衣物或包上用来装小物件的袋状部分", "A small sewn compartment for carrying things."),
        ],
        "example": "My ticket was in the inside pocket.",
    },
    "pot": {
        "phonetic": "pɒt",
        "senses": [
            ("n", "锅、罐；用于烹饪、盛装或栽培的容器", "A deep container used for cooking, storing, or growing plants."),
        ],
        "example": "Keep the lid on the pot until the rice is ready.",
    },
    "potato": {
        "phonetic": "pəˈteɪtəʊ",
        "senses": [
            ("n", "马铃薯、土豆；可食用、富含淀粉的地下块茎", "A starchy edible tuber grown underground."),
        ],
        "example": "Cut the potato into even pieces.",
    },
    "prison": {
        "phonetic": "ˈprɪzən",
        "senses": [
            ("n", "监狱；依法拘禁或关押服刑者的场所", "A secure institution where people are held in custody."),
        ],
        "example": "The former prison is now a museum.",
    },
    "pump": {
        "phonetic": "pʌmp",
        "senses": [
            ("n", "泵、打气筒；使液体或气体流动的装置", "A device that moves liquid or gas."),
            ("v", "泵送；用泵输送或打气", "Move liquid or gas using a pump."),
        ],
        "example": "I keep a small pump with my bicycle.",
    },
    "rail": {
        "phonetic": "reɪl",
        "senses": [
            ("n", "栏杆、扶手；起支撑或防护作用的长杆", "A long bar used for support or protection."),
            ("n", "铁轨；引导列车行驶的钢轨", "A steel track on which trains run."),
        ],
        "example": "Hold the rail as you climb the steps.",
    },
    "rat": {
        "phonetic": "ræt",
        "senses": [
            ("n", "大鼠；通常比小鼠体型大的长尾啮齿动物", "A long-tailed rodent generally larger than a mouse."),
        ],
        "example": "A rat slipped through a gap in the shed.",
    },
    "receipt": {
        "phonetic": "rɪˈsiːt",
        "senses": [
            ("n", "收据、小票；证明已经付款或收货的凭证", "A document confirming payment or delivery."),
        ],
        "example": "Keep the receipt until the refund arrives.",
    },
    "ring": {
        "phonetic": "rɪŋ",
        "senses": [
            ("n", "戒指；套在手指上的环状饰物", "A circular band worn on a finger."),
            ("n", "环；圆形或围成圈的物体", "A circular band or arrangement."),
            ("v", "响铃；打电话给某人", "Make a bell sound or call by phone."),
        ],
        "example": "She slipped the ring back on her finger.",
    },
    "rod": {
        "phonetic": "rɒd",
        "senses": [
            ("n", "杆、棒；细长且通常坚硬的直条", "A long, relatively rigid bar or pole."),
        ],
        "example": "Slide the curtain onto the rod.",
    },
    "roof": {
        "phonetic": "ruːf",
        "senses": [
            ("n", "屋顶；建筑物最上方遮风挡雨的覆盖结构", "The upper covering that protects a building."),
        ],
        "example": "Rain drummed on the metal roof.",
    },
    "root": {
        "phonetic": "ruːt",
        "senses": [
            ("n", "根；植物固定自身、吸收水分养分的器官", "The plant part that anchors it and absorbs water."),
            ("n", "根源；问题或现象最初的原因", "The underlying origin of something."),
        ],
        "example": "A tree root had lifted the paving stone.",
    },
    "sail": {
        "phonetic": "seɪl",
        "senses": [
            ("n", "帆；张在船上利用风力推动航行的布面", "Fabric spread on a boat to catch the wind."),
            ("v", "航行；乘船在水面行进", "Travel over water by boat."),
        ],
        "example": "A gust filled the sail.",
    },
    "school": {
        "phonetic": "skuːl",
        "senses": [
            ("n", "学校；系统教授学生知识和技能的机构", "An institution where students receive instruction."),
            ("n", "鱼群；一起游动的一群鱼", "A group of fish swimming together."),
        ],
        "example": "The school starts classes at nine.",
    },
    "scissors": {
        "phonetic": "ˈsɪzəz",
        "senses": [
            ("n", "剪刀；两片刀刃交叉开合以剪切的工具，常用复数", "A cutting tool with two pivoted blades, normally named in the plural."),
        ],
        "example": "These scissors cut fabric cleanly.",
    },
    "screw": {
        "phonetic": "skruː",
        "senses": [
            ("n", "螺钉；靠螺纹旋入材料起紧固作用的零件", "A threaded fastener turned into material."),
            ("v", "旋紧；通过转动使固定", "Fasten or tighten by turning."),
        ],
        "example": "One screw is missing from the hinge.",
    },
    "seed": {
        "phonetic": "siːd",
        "senses": [
            ("n", "种子；植物能萌发成新个体的繁殖单位", "A plant structure capable of developing into a new plant."),
        ],
        "example": "Press each seed gently into the soil.",
    },
    "sheep": {
        "phonetic": "ʃiːp",
        "senses": [
            ("n", "绵羊；常为取羊毛或肉而饲养的动物，单复数同形", "A wool-bearing farm animal with the same singular and plural form."),
        ],
        "example": "Several sheep were grazing behind the barn.",
    },
    "shelf": {
        "phonetic": "ʃelf",
        "senses": [
            ("n", "架子、搁板；固定或支撑物品的水平板面", "A horizontal board used for storage or display."),
        ],
        "example": "The atlas belongs on the bottom shelf.",
    },
    "ship": {
        "phonetic": "ʃɪp",
        "senses": [
            ("n", "船舶、大船；用于海上运输的大型船只", "A large vessel used for travel or transport by water."),
            ("v", "发运；把货物寄出或运走", "Dispatch goods for delivery."),
        ],
        "example": "The ship stayed in port overnight.",
    },
    "shirt": {
        "phonetic": "ʃɜːt",
        "senses": [
            ("n", "衬衫；覆盖上身、常带领子和袖子的衣服", "An upper-body garment, often with sleeves and a collar."),
        ],
        "example": "Iron the shirt while it's slightly damp.",
    },
    "shoe": {
        "phonetic": "ʃuː",
        "senses": [
            ("n", "鞋；保护脚部、通常有硬底的穿戴物", "A covering with a sole that protects the foot."),
        ],
        "example": "A pebble was stuck inside my shoe.",
    },
    "skin": {
        "phonetic": "skɪn",
        "senses": [
            ("n", "皮肤；包覆身体、抵御外界影响的组织", "The protective outer tissue covering the body."),
            ("n", "果皮；某些果蔬的外层", "The outer covering of certain fruits or vegetables."),
        ],
        "example": "Cold air makes my skin feel dry.",
    },
    "skirt": {
        "phonetic": "skɜːt",
        "senses": [
            ("n", "半身裙；从腰部往下穿、不分裤腿的服装", "A garment hanging from the waist without separate legs."),
        ],
        "example": "The skirt has two deep pockets.",
    },
    "snake": {
        "phonetic": "sneɪk",
        "senses": [
            ("n", "蛇；无足、身体细长的爬行动物", "A long, legless reptile."),
        ],
        "example": "A snake lay in the sun beside the path.",
    },
    "sock": {
        "phonetic": "sɒk",
        "senses": [
            ("n", "短袜；包住脚和部分小腿的衣物", "A garment covering the foot and part of the leg."),
        ],
        "example": "I found the missing sock inside a pillowcase.",
    },
    "spade": {
        "phonetic": "speɪd",
        "senses": [
            ("n", "锹、铲；带扁平金属头、用于掘土的工具", "A digging tool with a flat blade and handle."),
        ],
        "example": "Push the spade into the soil with your foot.",
    },
    "sponge": {
        "phonetic": "spʌndʒ",
        "senses": [
            ("n", "海绵；有许多孔隙、用于吸水或擦洗的材料", "A porous material used for absorbing water or cleaning."),
        ],
        "example": "Wipe the spill with a damp sponge.",
    },
    "spoon": {
        "phonetic": "spuːn",
        "senses": [
            ("n", "勺、匙；有柄和凹形勺头的餐具", "A utensil with a handle and shallow bowl."),
        ],
        "example": "Stir the honey in with a spoon.",
    },
    "spring": {
        "phonetic": "sprɪŋ",
        "senses": [
            ("n", "弹簧；受压或拉伸后能恢复形状的弹性部件", "An elastic component that returns towards its original shape."),
            ("n", "春季；冬季与夏季之间的季节", "The season between winter and summer."),
            ("n", "泉；地下水自然涌出的地方", "A place where groundwater flows to the surface."),
        ],
        "example": "A spring inside the pen pushes the tip out.",
    },
    "square": {
        "phonetic": "skweə",
        "senses": [
            ("n", "广场；城镇中供公众使用的开阔场地", "An open public space in a town or city."),
            ("n", "正方形；四边等长且四角为直角的图形", "A shape with four equal sides and four right angles."),
            ("adj", "方形的；具有正方形形状的", "Having the shape of a square."),
        ],
        "example": "The market fills the square on Fridays.",
    },
    "stamp": {
        "phonetic": "stæmp",
        "senses": [
            ("n", "邮票；贴在邮件上表示已付邮资的凭证", "A small label showing that postage has been paid."),
            ("v", "盖章；用印章留下标记", "Mark something by pressing a seal onto it."),
        ],
        "example": "Put a stamp in the top right corner.",
    },
    "star": {
        "phonetic": "stɑː",
        "senses": [
            ("n", "恒星；自身发光发热的天体", "A luminous astronomical body like the sun."),
            ("n", "明星；广受关注的演员或运动员", "A prominent performer or athlete."),
        ],
        "example": "We saw the first star just after sunset.",
    },
    "station": {
        "phonetic": "ˈsteɪʃən",
        "senses": [
            ("n", "车站；车辆按线路停靠、乘客上下的场所", "A place where passengers board or leave scheduled transport."),
            ("n", "工作站、台；为特定服务设立的地点", "A site equipped for a particular service."),
        ],
        "example": "Meet me outside the station at eight.",
    },
    "stem": {
        "phonetic": "stem",
        "senses": [
            ("n", "茎、梗；植物上支撑叶片、花或果实的部分", "The plant structure supporting leaves, flowers, or fruit."),
            ("v", "起源于；stem from 表示由……造成", "Originate from a particular cause."),
        ],
        "example": "Cut the stem just below a leaf.",
    },
    "stick": {
        "phonetic": "stɪk",
        "senses": [
            ("n", "棍、树枝；细长的木条或枝条", "A thin piece of wood or a small branch."),
            ("v", "粘住；使物体附着在表面", "Attach or remain attached to a surface."),
        ],
        "example": "She drew a map in the sand with a stick.",
    },
    "stocking": {
        "phonetic": "ˈstɒkɪŋ",
        "senses": [
            ("n", "长筒袜；贴身包住脚并向膝部或以上延伸的袜子", "A close-fitting garment covering the foot and much of the leg."),
        ],
        "example": "Her stocking caught on the edge of the chair.",
    },
    "stomach": {
        "phonetic": "ˈstʌmək",
        "senses": [
            ("n", "胃；暂存并开始消化食物的器官", "The digestive organ that receives food after swallowing."),
        ],
        "example": "My stomach rumbled halfway through the meeting.",
    },
    "store": {
        "phonetic": "stɔː",
        "senses": [
            ("n", "商店；向顾客出售商品的场所", "A shop that sells goods to customers."),
            ("v", "储存；留存物品或数据以供以后使用", "Keep goods or information for later use."),
        ],
        "example": "The corner store sells fresh bread.",
    },
    "street": {
        "phonetic": "striːt",
        "senses": [
            ("n", "街道；城镇内通常两旁有建筑物的道路", "A road in a town, usually lined with buildings."),
        ],
        "example": "Our street is closed for repairs.",
    },
    "sun": {
        "phonetic": "sʌn",
        "senses": [
            ("n", "太阳；为地球提供光与热的恒星", "The star that supplies the earth with light and heat."),
        ],
        "example": "The sun disappeared behind a cloud.",
    },
    "table": {
        "phonetic": "ˈteɪbəl",
        "senses": [
            ("n", "桌子；带平面和支撑结构的家具", "Furniture with a raised flat surface for work or meals."),
            ("n", "表格；按行列整理的数据", "Information arranged in rows and columns."),
        ],
        "example": "Set the plates on the table.",
    },
    "tail": {
        "phonetic": "teɪl",
        "senses": [
            ("n", "尾巴；动物身体后端伸出的部分", "An appendage extending from the rear of an animal."),
        ],
        "example": "The dog wagged its tail when the gate opened.",
    },
    "thread": {
        "phonetic": "θred",
        "senses": [
            ("n", "线、缝衣线；由纤维捻成的细长材料", "A thin strand of fibre used in sewing."),
            ("n", "讨论串；围绕同一主题的一组消息", "A connected sequence of messages on one topic."),
        ],
        "example": "Choose a thread that matches the fabric.",
    },
    "throat": {
        "phonetic": "θrəʊt",
        "senses": [
            ("n", "咽喉；颈部内空气和食物经过的部位", "The passage in the neck used for swallowing and breathing."),
        ],
        "example": "My throat felt dry after the talk.",
    },
    "thumb": {
        "phonetic": "θʌm",
        "senses": [
            ("n", "拇指；手上能与其他手指相对握持的粗短指", "The short digit that can oppose the fingers."),
        ],
        "example": "Press the centre of the lid with your thumb.",
    },
    "ticket": {
        "phonetic": "ˈtɪkɪt",
        "senses": [
            ("n", "票、入场券；证明可以乘车或入场的凭证", "A document or digital pass permitting travel or entry."),
        ],
        "example": "Show your ticket at the barrier.",
    },
    "toe": {
        "phonetic": "təʊ",
        "senses": [
            ("n", "脚趾；脚前端分开的短小部分之一", "One of the digits at the front of the foot."),
        ],
        "example": "I stubbed my toe on the bed frame.",
    },
    "tongue": {
        "phonetic": "tʌŋ",
        "senses": [
            ("n", "舌头；口内帮助尝味、讲话和吞咽的肌性器官", "The muscular organ used for tasting, speaking, and swallowing."),
            ("n", "语言；常见于 mother tongue（母语）", "A language, especially in the expression mother tongue."),
        ],
        "example": "The hot soup burnt my tongue.",
    },
    "tooth": {
        "phonetic": "tuːθ",
        "senses": [
            ("n", "牙齿；口内用于咬断或磨碎食物的坚硬结构", "A hard structure in the mouth used for biting or chewing."),
        ],
        "example": "The dentist repaired my chipped tooth.",
    },
    "town": {
        "phonetic": "taʊn",
        "senses": [
            ("n", "城镇；通常大于村庄而小于城市的聚居地", "A settlement generally larger than a village."),
        ],
        "example": "The town holds a market every Thursday.",
    },
    "train": {
        "phonetic": "treɪn",
        "senses": [
            ("n", "火车；沿铁轨运行、运送乘客或货物的车辆", "A rail vehicle or connected set of carriages."),
            ("v", "训练；通过练习培养技能", "Develop skills through instruction or practice."),
        ],
        "example": "The last train leaves at eleven.",
    },
    "tray": {
        "phonetic": "treɪ",
        "senses": [
            ("n", "托盘；端送或承放物品的浅平器具", "A shallow flat container used for carrying items."),
        ],
        "example": "Carry the cups on a tray.",
    },
    "tree": {
        "phonetic": "triː",
        "senses": [
            ("n", "树、乔木；通常有明显木质主干的多年生植物", "A woody perennial plant usually having a main trunk."),
        ],
        "example": "We planted a tree beside the bench.",
    },
    "trousers": {
        "phonetic": "ˈtraʊzəz",
        "senses": [
            ("n", "长裤；从腰部穿下、两腿分开的服装，通常用复数", "A garment covering the legs separately, normally named in the plural."),
        ],
        "example": "These trousers need taking up at the ankle.",
    },
    "umbrella": {
        "phonetic": "ʌmˈbrelə",
        "senses": [
            ("n", "伞；可撑开以遮雨或遮阳的手持用具", "A handheld folding canopy for protection from rain or sun."),
        ],
        "example": "My umbrella turned inside out in the wind.",
    },
    "wall": {
        "phonetic": "wɔːl",
        "senses": [
            ("n", "墙、围墙；分隔空间或承托建筑的直立结构", "An upright structure dividing space or supporting a building."),
        ],
        "example": "The clock hangs on the wall above my desk.",
    },
    "watch": {
        "phonetic": "wɒtʃ",
        "senses": [
            ("n", "手表；随身佩戴以查看时间的计时器", "A small timepiece worn on the body."),
            ("v", "观看、留意；持续注视以观察变化", "Look at something attentively over time."),
        ],
        "example": "My watch is running two minutes slow.",
    },
    "wheel": {
        "phonetic": "wiːl",
        "senses": [
            ("n", "轮、车轮；绕轴转动以带动物体移动的圆形部件", "A circular part that rotates around an axle."),
        ],
        "example": "The front wheel wobbles when I brake.",
    },
    "whip": {
        "phonetic": "wɪp",
        "senses": [
            ("n", "鞭子；带有柔韧长条和手柄的器具", "A flexible lash attached to a handle."),
            ("v", "打发、搅打；快速搅拌使空气混入", "Beat food rapidly to incorporate air."),
        ],
        "example": "An old riding whip hung in the stable.",
    },
    "whistle": {
        "phonetic": "ˈwɪsəl",
        "senses": [
            ("n", "哨子；吹气时发出尖亮信号声的小器具", "A small device blown to make a high signal sound."),
            ("v", "吹口哨；用嘴发出高而清亮的声音", "Produce a high sound by blowing through the lips."),
        ],
        "example": "The referee blew the whistle.",
    },
    "window": {
        "phonetic": "ˈwɪndəʊ",
        "senses": [
            ("n", "窗户；墙上用于采光通风、常装有玻璃的开口", "An opening, often glazed, admitting light or air."),
        ],
        "example": "Open the window a little wider.",
    },
    "wing": {
        "phonetic": "wɪŋ",
        "senses": [
            ("n", "翅膀、机翼；动物或飞机借以飞行的结构", "A structure enabling flight in an animal or aircraft."),
            ("n", "侧翼、侧楼；建筑物向侧面延伸的部分", "A section extending from a main building."),
        ],
        "example": "The bird tucked its head under one wing.",
    },
    "wire": {
        "phonetic": "ˈwaɪə",
        "senses": [
            ("n", "金属丝、电线；拉成细长形的金属材料", "Metal drawn into a thin strand, often for carrying current."),
        ],
        "example": "A length of wire held the gate shut.",
    },
    "worm": {
        "phonetic": "wɜːm",
        "senses": [
            ("n", "蠕虫；蚯蚓等身体柔软、细长的无脊椎动物", "A soft-bodied, elongated invertebrate such as an earthworm."),
        ],
        "example": "A worm wriggled back into the soil.",
    },
    # 常见性质
    "able": {
        "phonetic": "ˈeɪbəl",
        "senses": [
            ("adj", "能够的；be able to 后接动词表示有能力或条件做到", "Having the skill or opportunity to do something."),
        ],
        "example": "Will you be able to collect the keys?",
    },
    "acid": {
        "phonetic": "ˈæsɪd",
        "senses": [
            ("adj", "酸性的；具有酸的化学性质或明显酸味的", "Having acidic properties or a sharp sour taste."),
            ("n", "酸；一类在反应中可提供质子的物质", "A substance that can donate a proton in a reaction."),
        ],
        "example": "Blueberries grow well in acid soil.",
    },
    "angry": {
        "phonetic": "ˈæŋɡri",
        "senses": [
            ("adj", "生气的；因受冒犯或遭遇不公而愤怒的", "Feeling strong displeasure about something."),
        ],
        "example": "She was angry about the unexplained charge.",
    },
    "automatic": {
        "phonetic": "ˌɔːtəˈmætɪk",
        "senses": [
            ("adj", "自动的；按设定自行运行、无需持续人工控制的", "Operating by itself once activated."),
        ],
        "example": "The doors have an automatic locking system.",
    },
    "beautiful": {
        "phonetic": "ˈbjuːtɪfəl",
        "senses": [
            ("adj", "美丽的、优美的；给感官或心灵带来愉悦的", "Giving great pleasure through appearance, sound, or form."),
        ],
        "example": "The choir sang a beautiful old melody.",
    },
    "black": {
        "phonetic": "blæk",
        "senses": [
            ("adj", "黑色的；呈现近乎不反光的暗色", "Having the darkest colour, like soot."),
        ],
        "example": "Use black ink when you sign the form.",
    },
    "boiling": {
        "phonetic": "ˈbɔɪlɪŋ",
        "senses": [
            ("adj", "沸腾的；液体受热达到沸点并产生气泡的", "At the temperature where bubbles of vapour form throughout a liquid."),
        ],
        "example": "Drop the pasta into boiling water.",
    },
    "bright": {
        "phonetic": "braɪt",
        "senses": [
            ("adj", "明亮的；发光强或光线充足的", "Giving off or receiving plenty of light."),
            ("adj", "聪明的；理解或学习很快的", "Quick to understand or learn."),
        ],
        "example": "We chose a bright room for the workshop.",
    },
    "broken": {
        "phonetic": "ˈbrəʊkən",
        "senses": [
            ("adj", "破损的、失灵的；因损伤而无法正常使用的", "Damaged or no longer functioning properly."),
        ],
        "example": "Report the broken lift to reception.",
    },
    "brown": {
        "phonetic": "braʊn",
        "senses": [
            ("adj", "棕色的、褐色的；颜色近似木材或咖啡的", "Having a colour like wood or coffee."),
        ],
        "example": "Wrap the parcel in brown paper.",
    },
    "cheap": {
        "phonetic": "tʃiːp",
        "senses": [
            ("adj", "便宜的；价格低或花费较少的", "Costing relatively little money."),
            ("adj", "劣质的；做工或材料显得粗糙的", "Of low quality or poor workmanship."),
        ],
        "example": "We found a cheap room near the station.",
    },
    "chemical": {
        "phonetic": "ˈkemɪkəl",
        "senses": [
            ("adj", "化学的；涉及物质组成、性质或反应的", "Relating to substances and how they react."),
            ("n", "化学品；具有特定组成的物质", "A substance with a particular chemical composition."),
        ],
        "example": "Rust forms through a chemical reaction.",
    },
    "chief": {
        "phonetic": "tʃiːf",
        "senses": [
            ("adj", "首要的、主要的；在重要性或地位上居首的", "Most important or highest in rank."),
            ("n", "首领、主管；负责一个团体的人", "The leader of a group or organization."),
        ],
        "example": "Cost is our chief concern.",
    },
    "clean": {
        "phonetic": "kliːn",
        "senses": [
            ("adj", "干净的；没有污垢、污染或杂质的", "Free from dirt or contamination."),
            ("v", "清洁；去除污物", "Remove dirt from a surface or object."),
        ],
        "example": "Dry the jars with a clean towel.",
    },
    "clear": {
        "phonetic": "klɪə",
        "senses": [
            ("adj", "清楚的；容易听懂、看清或理解的", "Easy to see, hear, or understand."),
            ("adj", "透明的；视线可以穿透的", "Easy to see through."),
            ("v", "清除；移走妨碍或占据空间的东西", "Remove what is blocking or occupying a space."),
        ],
        "example": "The instructions were clear enough to follow.",
    },
    "common": {
        "phonetic": "ˈkɒmən",
        "senses": [
            ("adj", "常见的；经常发生或普遍存在的", "Frequently found or happening often."),
            ("adj", "共有的；多方共同拥有或具有的", "Shared by two or more people or things."),
        ],
        "example": "Delays are common on rainy mornings.",
    },
    "complex": {
        "phonetic": "ˈkɒmpleks",
        "senses": [
            ("adj", "复杂的；包含许多相互关联部分的", "Made up of many connected elements."),
            ("n", "建筑群；功能相关的一组设施", "A group of related buildings or facilities."),
        ],
        "example": "Break the complex task into smaller steps.",
    },
    "conscious": {
        "phonetic": "ˈkɒnʃəs",
        "senses": [
            ("adj", "神志清醒的；能感知周围情况的", "Awake and aware of one's surroundings."),
            ("adj", "有意识的；经过刻意考虑的", "Deliberate rather than accidental."),
        ],
        "example": "The cyclist was conscious when help arrived.",
    },
    "cut": {
        "phonetic": "kʌt",
        "senses": [
            ("adj", "切下的、剪下的；与原来的整体分离的", "Separated from the original whole by cutting."),
            ("v", "切、割；用利器使东西分开", "Divide or open something with a sharp edge."),
            ("n", "切口、割伤；利器造成的开口", "An opening or injury made by a sharp edge."),
        ],
        "example": "Put the cut flowers in fresh water.",
    },
    "deep": {
        "phonetic": "diːp",
        "senses": [
            ("adj", "深的；从表面或开口向内延伸得远的", "Extending far below a surface or inwards from an opening."),
            ("adj", "深沉的；声音低而浑厚的", "Low and resonant in sound."),
        ],
        "example": "Keep the documents in the deep drawer.",
    },
    "dependent": {
        "phonetic": "dɪˈpendənt",
        "senses": [
            ("adj", "依赖的；dependent on 表示需要他人或条件支持", "Relying on someone or something for support."),
        ],
        "example": "The village is dependent on the ferry.",
    },
    "early": {
        "phonetic": "ˈɜːli",
        "senses": [
            ("adj", "早期的；属于一段时间开始阶段的", "Belonging to the beginning of a period."),
            ("adv", "提早；早于预定或通常时间", "Before the usual or expected time."),
        ],
        "example": "The trees flower in early spring.",
    },
    "elastic": {
        "phonetic": "ɪˈlæstɪk",
        "senses": [
            ("adj", "有弹性的；拉伸后能够恢复原状的", "Able to stretch and return towards its original shape."),
            ("n", "松紧带；可拉伸的带状材料", "A stretchable strip or band."),
        ],
        "example": "The trousers have an elastic waistband.",
    },
    "electric": {
        "phonetic": "ɪˈlektrɪk",
        "senses": [
            ("adj", "电动的、用电的；由电力驱动或产生的", "Powered by or involving electricity."),
        ],
        "example": "An electric pump keeps the water moving.",
    },
    "equal": {
        "phonetic": "ˈiːkwəl",
        "senses": [
            ("adj", "相等的；数量、大小、地位或权利相同的", "The same in amount, size, status, or entitlement."),
            ("v", "等于；在数值或程度上相同", "Be the same in value or degree."),
        ],
        "example": "Divide the dough into six equal pieces.",
    },
    "fat": {
        "phonetic": "fæt",
        "senses": [
            ("adj", "肥胖的；身体积存较多脂肪的", "Having a large amount of body fat."),
            ("n", "脂肪；动物体内或食物中的油脂", "An oily substance stored in the body or found in food."),
        ],
        "example": "A fat squirrel balanced on the narrow branch.",
    },
    "fertile": {
        "phonetic": "ˈfɜːtaɪl",
        "senses": [
            ("adj", "肥沃的；适宜作物生长、产量较高的", "Able to support abundant plant growth."),
            ("adj", "能繁殖的；能产生后代的", "Biologically capable of reproduction."),
        ],
        "example": "Farmers grow several crops in this fertile valley.",
    },
    "first": {
        "phonetic": "fɜːst",
        "senses": [
            ("adj", "第一的、最初的；在顺序上居首位的", "Coming before all others in a sequence."),
            ("adv", "首先；在做别的事情以前", "Before doing anything else."),
        ],
        "example": "Take the first exit after the tunnel.",
    },
    "fixed": {
        "phonetic": "fɪkst",
        "senses": [
            ("adj", "固定的；事先确定或牢固安装、不能随意改变的", "Set in advance or firmly secured in position."),
        ],
        "example": "The repair comes at a fixed price.",
    },
    "flat": {
        "phonetic": "flæt",
        "senses": [
            ("adj", "平的；表面没有明显起伏或弯曲的", "Having a level, even surface."),
            ("n", "公寓；建筑物中成套的住宅，常用于英式英语", "A self-contained home within a larger building."),
        ],
        "example": "Let the paper dry on a flat surface.",
    },
    "free": {
        "phonetic": "friː",
        "senses": [
            ("adj", "免费的；无需付费即可获得或使用的", "Available without payment."),
            ("adj", "自由的；不受束缚或没有约定占用的", "Unrestricted or available for use."),
            ("v", "释放；使人或物摆脱约束", "Release someone or something from restraint."),
        ],
        "example": "Admission is free on Wednesday evenings.",
    },
    "frequent": {
        "phonetic": "ˈfriːkwənt",
        "senses": [
            ("adj", "频繁的；在较短间隔内反复发生的", "Occurring often at short intervals."),
        ],
        "example": "Frequent stops made the journey longer.",
    },
    "full": {
        "phonetic": "fʊl",
        "senses": [
            ("adj", "满的；空间或容量已经被占用的", "Containing as much as it can hold."),
            ("adj", "饱的；已吃够食物的", "Having eaten enough food."),
        ],
        "example": "The bin is full again.",
    },
    "general": {
        "phonetic": "ˈdʒenərəl",
        "senses": [
            ("adj", "概括的、总体的；着眼于主要方面而非个别细节的", "Covering the main aspects without focusing on details."),
            ("n", "将军；军队中的高级军官", "A high-ranking military officer."),
        ],
        "example": "The map gives a general idea of the route.",
    },
    "good": {
        "phonetic": "ɡʊd",
        "senses": [
            ("adj", "好的；质量高、合适或能达到预期标准的", "Of high quality or suitable for a purpose."),
            ("adj", "有益的；对人或事物有积极作用的", "Beneficial to someone or something."),
        ],
        "example": "That shelf is a good place for the radio.",
    },
    "great": {
        "phonetic": "ɡreɪt",
        "senses": [
            ("adj", "很大的；程度、数量或重要性显著的", "Large in extent, intensity, or importance."),
            ("adj", "出色的；值得称赞或让人愉快的", "Excellent or particularly enjoyable."),
        ],
        "example": "The volunteers took great care with each box.",
    },
    "grey": {
        "phonetic": "ɡreɪ",
        "senses": [
            ("adj", "灰色的；呈黑白之间色调的", "Having a colour between black and white."),
            ("n", "灰色；介于黑与白之间的颜色", "A colour intermediate between black and white."),
        ],
        "example": "A grey cloud hung over the ridge.",
    },
    "hanging": {
        "phonetic": "ˈhæŋɪŋ",
        "senses": [
            ("adj", "悬挂着的；从上方固定点垂下的", "Suspended from a support above."),
        ],
        "example": "We planted herbs in a hanging basket.",
    },
    "happy": {
        "phonetic": "ˈhæpi",
        "senses": [
            ("adj", "高兴的、满意的；感到愉快或对结果满意的", "Feeling pleasure or satisfaction."),
        ],
        "example": "I'm happy with the way the repair turned out.",
    },
    "hard": {
        "phonetic": "hɑːd",
        "senses": [
            ("adj", "坚硬的；难以切开、弯曲或压入的", "Firm and resistant to pressure."),
            ("adj", "困难的；需要很大努力的", "Difficult and demanding effort."),
            ("adv", "努力地；用很大力气", "With great effort or force."),
        ],
        "example": "The ground was too hard to dig.",
    },
    "healthy": {
        "phonetic": "ˈhelθi",
        "senses": [
            ("adj", "健康的；身体状况良好或有益于健康的", "In good health or favourable to health."),
        ],
        "example": "The tree looks healthy despite the dry summer.",
    },
    "high": {
        "phonetic": "haɪ",
        "senses": [
            ("adj", "高的；位置、数量或水平在较高处的", "Far above the ground or above a usual level."),
        ],
        "example": "The books are on a high shelf.",
    },
    "hollow": {
        "phonetic": "ˈhɒləʊ",
        "senses": [
            ("adj", "中空的；外部有壁而内部为空的", "Having an empty space inside."),
        ],
        "example": "The bird nested in a hollow tree.",
    },
    "important": {
        "phonetic": "ɪmˈpɔːtənt",
        "senses": [
            ("adj", "重要的；对结果或决定有显著影响的", "Having a significant effect or value."),
        ],
        "example": "Keep important documents in a dry place.",
    },
    "kind": {
        "phonetic": "kaɪnd",
        "senses": [
            ("adj", "友善的；体谅并愿意帮助别人的", "Considerate and willing to help others."),
            ("n", "种类；有共同特点的一组事物", "A type or category sharing features."),
        ],
        "example": "It was kind of you to wait.",
    },
    "like": {
        "phonetic": "laɪk",
        "senses": [
            ("prep", "像、类似；用于比较相似的人或事物", "Similar to someone or something."),
            ("v", "喜欢；觉得愉快或合意", "Find someone or something pleasing."),
            ("adj", "相似的；具有相同性质的", "Similar in nature or character."),
        ],
        "example": "The stone felt like glass.",
    },
    "living": {
        "phonetic": "ˈlɪvɪŋ",
        "senses": [
            ("adj", "活着的；有生命、仍在生长或活动的", "Alive and carrying out life processes."),
            ("n", "生计；维持生活所需的收入", "The income needed to support oneself."),
        ],
        "example": "The pond is full of living things.",
    },
    "long": {
        "phonetic": "lɒŋ",
        "senses": [
            ("adj", "长的；空间距离大或持续时间久的", "Covering a great distance or lasting considerable time."),
            ("v", "渴望；long for 表示非常想得到", "Have a strong desire for something."),
        ],
        "example": "We took the long way home.",
    },
    "male": {
        "phonetic": "meɪl",
        "senses": [
            ("adj", "雄性的、男性的；属于雄性生物类别的", "Belonging to the sex typically producing sperm."),
        ],
        "example": "The male bird has a brighter tail.",
    },
    "married": {
        "phonetic": "ˈmærid",
        "senses": [
            ("adj", "已婚的；处于婚姻关系之中的", "In a legally or socially recognized marriage."),
        ],
        "example": "They've been married for twenty years.",
    },
    "material": {
        "phonetic": "məˈtɪəriəl",
        "senses": [
            ("adj", "物质的；与有形物品或实际资源有关的", "Relating to physical possessions or resources."),
            ("n", "材料；用于制作物品的物质", "A substance used to make something."),
            ("adj", "重大的；会实质性影响判断或结果的", "Significant enough to affect a decision."),
        ],
        "example": "The charity provides material support to families.",
    },
    "medical": {
        "phonetic": "ˈmedɪkəl",
        "senses": [
            ("adj", "医疗的、医学的；与疾病诊治或医学工作有关的", "Relating to medicine or the treatment of illness."),
        ],
        "example": "Bring your medical records to the appointment.",
    },
    "military": {
        "phonetic": "ˈmɪlɪtri",
        "senses": [
            ("adj", "军事的；与军队、国防或军务有关的", "Relating to armed forces or their activities."),
        ],
        "example": "The building once served as a military hospital.",
    },
    "natural": {
        "phonetic": "ˈnætʃərəl",
        "senses": [
            ("adj", "天然的；由自然过程形成、非人工制造的", "Produced by nature rather than by manufacture."),
            ("adj", "自然的；并不做作或令人意外的", "Spontaneous or readily understandable."),
        ],
        "example": "The cave stays cool through natural ventilation.",
    },
    "necessary": {
        "phonetic": "ˈnesəsəri",
        "senses": [
            ("adj", "必要的；为实现某目的所必需的", "Required for a particular purpose."),
        ],
        "example": "Take only the tools necessary for the repair.",
    },
    "new": {
        "phonetic": "njuː",
        "senses": [
            ("adj", "新的；刚制作、取得或开始使用的", "Recently made, acquired, or introduced."),
        ],
        "example": "The new timetable starts on Monday.",
    },
    "normal": {
        "phonetic": "ˈnɔːməl",
        "senses": [
            ("adj", "正常的、通常的；符合常态或预期情况的", "Usual or within an expected range."),
        ],
        "example": "Service should return to normal speed tonight.",
    },
    "open": {
        "phonetic": "ˈəʊpən",
        "senses": [
            ("adj", "开着的；允许通行、进入或使用的", "Not closed, or available for access."),
            ("v", "打开；使某处可以进入或使用", "Make something accessible by removing a closure."),
        ],
        "example": "Leave the gate open for the delivery.",
    },
    "parallel": {
        "phonetic": "ˈpærəlel",
        "senses": [
            ("adj", "平行的；在同一平面延伸而始终等距的", "Running alongside at a constant separation."),
        ],
        "example": "Draw two parallel lines across the page.",
    },
    "past": {
        "phonetic": "pɑːst",
        "senses": [
            ("adj", "过去的；属于现在以前某一时期的", "Belonging to a time before the present."),
            ("prep", "经过；越过某处或晚于某时", "Beyond a point in space or time."),
            ("n", "过去；已经发生的事情或时代", "Time and events before the present."),
        ],
        "example": "We looked through photos from past summers.",
    },
    "physical": {
        "phonetic": "ˈfɪzɪkəl",
        "senses": [
            ("adj", "身体的；涉及身体活动、健康或力量的", "Relating to the body or bodily activity."),
            ("adj", "物质的；具有实体而可感知的", "Having a tangible material form."),
        ],
        "example": "The job involves some physical effort.",
    },
    "political": {
        "phonetic": "pəˈlɪtɪkəl",
        "senses": [
            ("adj", "政治的；与政府、权力分配或公共决策有关的", "Relating to government, power, or public policy."),
        ],
        "example": "The survey asked about political views.",
    },
    "poor": {
        "phonetic": "pɔː",
        "senses": [
            ("adj", "贫穷的；缺乏维持生活所需资源的", "Lacking sufficient money or resources."),
            ("adj", "差的；质量或效果低于要求的", "Below a reasonable standard."),
        ],
        "example": "The fund helps students from poor families.",
    },
    "possible": {
        "phonetic": "ˈpɒsəbəl",
        "senses": [
            ("adj", "可能的、可行的；在条件允许时能够发生或做到的", "Capable of happening or being done."),
        ],
        "example": "Is it possible to change the delivery date?",
    },
    "present": {
        "phonetic": "ˈprezənt",
        "senses": [
            ("adj", "在场的；出席某一地点或活动的", "At a particular place or event."),
            ("adj", "目前的；属于现在这个时期的", "Existing at the current time."),
            ("n", "礼物；赠送给他人的物品", "Something given as a gift."),
        ],
        "example": "All six members were present at the meeting.",
    },
    "private": {
        "phonetic": "ˈpraɪvət",
        "senses": [
            ("adj", "私人的；限于特定个人或团体使用、知悉的", "Restricted to particular people rather than open to everyone."),
        ],
        "example": "Keep your private notes in a separate folder.",
    },
    "probable": {
        "phonetic": "ˈprɒbəbəl",
        "senses": [
            ("adj", "很可能的；有较大把握会发生或属实的", "Likely to happen or to be true."),
        ],
        "example": "Fog is the most probable cause of the delay.",
    },
    "quick": {
        "phonetic": "kwɪk",
        "senses": [
            ("adj", "迅速的；动作快或所需时间短的", "Moving fast or taking little time."),
        ],
        "example": "We have time for a quick lunch.",
    },
    "quiet": {
        "phonetic": "ˈkwaɪət",
        "senses": [
            ("adj", "安静的；声音少、音量低或不受干扰的", "Making little noise or free from disturbance."),
        ],
        "example": "Choose a quiet place to record your voice.",
    },
    "ready": {
        "phonetic": "ˈredi",
        "senses": [
            ("adj", "准备好的；已具备立即开始或使用的条件", "Prepared and available for immediate action or use."),
        ],
        "example": "Let me know when the files are ready.",
    },
    "red": {
        "phonetic": "red",
        "senses": [
            ("adj", "红色的；呈现类似成熟番茄的颜色", "Having a colour like that of a ripe tomato."),
        ],
        "example": "Stop when the light turns red.",
    },
    "regular": {
        "phonetic": "ˈreɡjələ",
        "senses": [
            ("adj", "有规律的；按照固定间隔或模式发生的", "Following a consistent pattern or interval."),
            ("adj", "常来的；经常使用某项服务的", "Returning or participating habitually."),
        ],
        "example": "The plants need regular watering.",
    },
    "responsible": {
        "phonetic": "rɪˈspɒnsəbəl",
        "senses": [
            ("adj", "负责的；responsible for 表示有职责照管某事", "Having a duty to look after a task or person."),
            ("adj", "应负责任的；是某事的起因", "Accountable for causing a result."),
        ],
        "example": "Who's responsible for checking the doors?",
    },
    "right": {
        "phonetic": "raɪt",
        "senses": [
            ("adj", "正确的；与事实或恰当做法相符的", "Correct or appropriate in the circumstances."),
            ("adj", "右边的；与左边相对的", "On the side opposite the left."),
            ("n", "权利；依法或依原则享有的资格", "An entitlement recognized by law or principle."),
        ],
        "example": "Are we on the right platform?",
    },
    "round": {
        "phonetic": "raʊnd",
        "senses": [
            ("adj", "圆的；呈圆形或近似球形的", "Shaped like a circle or ball."),
            ("n", "一轮；系列活动中的一个阶段", "One stage in a repeated series."),
        ],
        "example": "We sat around a round table.",
    },
    "same": {
        "phonetic": "seɪm",
        "senses": [
            ("adj", "同一的、相同的；与前述对象一致，常与 the 连用", "Identical to or shared with another, usually following the."),
        ],
        "example": "We caught the same train yesterday.",
    },
    "second": {
        "phonetic": "ˈsekənd",
        "senses": [
            ("adj", "第二的；排在第一之后的", "Coming immediately after the first."),
            ("n", "秒；一分钟的六十分之一", "One sixtieth of a minute."),
        ],
        "example": "Take the second turning on the right.",
    },
    "separate": {
        "phonetic": "ˈsepərət, ˈsepəreɪt",
        "senses": [
            ("adj", "分开的；各自独立、未连在一起的", "Distinct or kept apart from another thing."),
            ("v", "分开、分离；使彼此不再相连，末音节读 reɪt", "Divide things or move them apart."),
        ],
        "example": "Keep the two sets of keys in separate drawers.",
    },
    "serious": {
        "phonetic": "ˈsɪəriəs",
        "senses": [
            ("adj", "严重的；可能有重大后果、值得重视的", "Important enough to cause concern or require action."),
            ("adj", "认真的；并非开玩笑的", "Sincere and not joking."),
        ],
        "example": "A water leak can cause serious damage.",
    },
    "sharp": {
        "phonetic": "ʃɑːp",
        "senses": [
            ("adj", "锋利的；刃或尖端容易切入物体的", "Having an edge or point that cuts easily."),
            ("adj", "急剧的；在很短时间内变化显著的", "Sudden and marked in degree."),
        ],
        "example": "Watch out for the sharp edge of the tin.",
    },
    "smooth": {
        "phonetic": "smuːð",
        "senses": [
            ("adj", "光滑的；表面平整、摸起来没有明显凸起的", "Having an even surface without rough patches."),
        ],
        "example": "Sand the wood until it feels smooth.",
    },
    "sticky": {
        "phonetic": "ˈstɪki",
        "senses": [
            ("adj", "黏的；接触后容易附着在其他表面上的", "Tending to adhere to other surfaces."),
        ],
        "example": "Wipe the sticky handle with warm water.",
    },
    "stiff": {
        "phonetic": "stɪf",
        "senses": [
            ("adj", "僵硬的、不易弯曲的；活动时缺乏灵活性的", "Rigid or difficult to bend or move."),
        ],
        "example": "My shoulders feel stiff after the long drive.",
    },
    "straight": {
        "phonetic": "streɪt",
        "senses": [
            ("adj", "直的；没有弯曲或偏斜的", "Extending without bends or curves."),
            ("adv", "直接地；沿直线或径直前往", "Directly or without a detour."),
        ],
        "example": "Use a ruler to draw a straight line.",
    },
    "strong": {
        "phonetic": "strɒŋ",
        "senses": [
            ("adj", "强壮的、结实的；能承受力量或重量的", "Having power or the ability to withstand strain."),
            ("adj", "浓烈的；气味、味道或作用显著的", "Intense in flavour, smell, or effect."),
        ],
        "example": "We need a strong box for these books.",
    },
    "sudden": {
        "phonetic": "ˈsʌdən",
        "senses": [
            ("adj", "突然的；迅速出现且事前难以预料的", "Happening quickly and unexpectedly."),
        ],
        "example": "A sudden gust slammed the door.",
    },
    "sweet": {
        "phonetic": "swiːt",
        "senses": [
            ("adj", "甜的；具有近似糖的味道的", "Having a taste like sugar."),
            ("adj", "体贴的、可爱的；令人感到亲切的", "Kind, affectionate, or endearing."),
        ],
        "example": "The carrots taste sweet after roasting.",
    },
    "tall": {
        "phonetic": "tɔːl",
        "senses": [
            ("adj", "高的、高个子的；从底到顶高度较大的", "Having considerable height from base to top."),
        ],
        "example": "The tall hedge blocks the afternoon sun.",
    },
    "thick": {
        "phonetic": "θɪk",
        "senses": [
            ("adj", "厚的；两个相对表面之间距离较大的", "Measuring a considerable distance between opposite surfaces."),
            ("adj", "浓稠的；液体不易流动的", "Having a dense consistency that flows slowly."),
        ],
        "example": "These thick curtains keep the room warm.",
    },
    "tight": {
        "phonetic": "taɪt",
        "senses": [
            ("adj", "紧的；贴得紧密、缺少活动空间的", "Fitting closely with little freedom of movement."),
            ("adj", "紧张的；时间或预算余量很小的", "Leaving little spare time or money."),
        ],
        "example": "The lid is too tight to open by hand.",
    },
    "tired": {
        "phonetic": "ˈtaɪəd",
        "senses": [
            ("adj", "疲倦的；因活动或睡眠不足而想休息的", "Needing rest after effort or lack of sleep."),
        ],
        "example": "I was too tired to finish the last chapter.",
    },
    "true": {
        "phonetic": "truː",
        "senses": [
            ("adj", "真实的、正确的；与事实一致的", "Consistent with what actually happened or exists."),
        ],
        "example": "Is it true that the museum stays open late?",
    },
    "violent": {
        "phonetic": "ˈvaɪələnt",
        "senses": [
            ("adj", "猛烈的；力量强、可能造成破坏的", "Intense and potentially destructive."),
            ("adj", "暴力的；使用伤害他人的力量的", "Using physical force to cause harm."),
        ],
        "example": "A violent storm swept across the coast.",
    },
    "waiting": {
        "phonetic": "ˈweɪtɪŋ",
        "senses": [
            ("adj", "等候的；正在等待，或供人等候时使用的", "Remaining until something happens, or intended for use while waiting."),
        ],
        "example": "The nurse showed us into the waiting room.",
    },
    "warm": {
        "phonetic": "wɔːm",
        "senses": [
            ("adj", "温暖的；温度适中、令人舒适的", "Moderately hot in a pleasant way."),
            ("adj", "热情的；使人感到亲切的", "Friendly and welcoming."),
        ],
        "example": "Rinse the cloth in warm water.",
    },
    "wet": {
        "phonetic": "wet",
        "senses": [
            ("adj", "湿的；表面或内部含有水分的", "Covered with or containing water."),
        ],
        "example": "Leave your wet shoes by the door.",
    },
    "wide": {
        "phonetic": "waɪd",
        "senses": [
            ("adj", "宽的；两侧之间距离较大的", "Measuring a considerable distance from side to side."),
        ],
        "example": "The hallway is wide enough for a wheelchair.",
    },
    "wise": {
        "phonetic": "waɪz",
        "senses": [
            ("adj", "明智的；能凭经验作出审慎判断的", "Showing sound judgement based on experience."),
        ],
        "example": "Booking the earlier train was a wise decision.",
    },
    "yellow": {
        "phonetic": "ˈjeləʊ",
        "senses": [
            ("adj", "黄色的；呈现类似柠檬皮的颜色", "Having a colour like the skin of a lemon."),
        ],
        "example": "Look for the yellow sign above the stairs.",
    },
    "young": {
        "phonetic": "jʌŋ",
        "senses": [
            ("adj", "年轻的、幼小的；处在生命或成长早期的", "At an early stage of life or development."),
        ],
        "example": "Protect young plants from the frost.",
    },
    # 反义性质
    "awake": {
        "phonetic": "əˈweɪk",
        "senses": [
            ("adj", "醒着的；没有睡着、能感知周围的", "Not asleep and aware of one's surroundings."),
        ],
        "example": "The noise kept us awake until midnight.",
    },
    "bad": {
        "phonetic": "bæd",
        "senses": [
            ("adj", "糟糕的；质量低、造成不良结果的", "Of poor quality or having a harmful effect."),
            ("adj", "变质的；食物已不适合食用的", "Spoiled and no longer fit to eat."),
        ],
        "example": "The delay left a bad impression.",
    },
    "bent": {
        "phonetic": "bent",
        "senses": [
            ("adj", "弯曲的；偏离原本直线形状的", "Curved or forced out of a straight shape."),
        ],
        "example": "Replace the bent pin before using the hinge.",
    },
    "bitter": {
        "phonetic": "ˈbɪtə",
        "senses": [
            ("adj", "苦的；具有咖啡或柚皮一类味道的", "Having a sharp taste like unsweetened coffee."),
            ("adj", "愤愤不平的；因不公或失望而怨恨的", "Resentful about a disappointment or injustice."),
        ],
        "example": "The orange peel made the sauce bitter.",
    },
    "blue": {
        "phonetic": "bluː",
        "senses": [
            ("adj", "蓝色的；呈现类似晴空的颜色", "Having a colour like that of a clear daytime sky."),
            ("adj", "忧郁的；感到闷闷不乐的", "Feeling sad or low in spirits."),
        ],
        "example": "Put the forms in the blue folder.",
    },
    "certain": {
        "phonetic": "ˈsɜːtən",
        "senses": [
            ("adj", "确信的；对某事有把握、没有疑虑的", "Confident that something is true."),
            ("adj", "某些的；有所指但未明确指出的", "Particular but not explicitly identified."),
        ],
        "example": "Are you certain the booking is for tonight?",
    },
    "cold": {
        "phonetic": "kəʊld",
        "senses": [
            ("adj", "冷的；温度低或使人感到寒冷的", "At a low temperature or giving a sensation of chill."),
            ("n", "感冒；常伴鼻塞等症状的呼吸道感染", "A common viral infection of the upper airways."),
        ],
        "example": "Run cold water over the cloth.",
    },
    "complete": {
        "phonetic": "kəmˈpliːt",
        "senses": [
            ("adj", "完整的；具备全部所需部分的", "Containing every required part."),
            ("v", "完成；把任务进行到结束", "Finish a task or supply what is missing."),
        ],
        "example": "The library has a complete set of her novels.",
    },
    "cruel": {
        "phonetic": "ˈkruːəl",
        "senses": [
            ("adj", "残忍的；故意造成痛苦或对痛苦冷漠的", "Deliberately causing suffering or indifferent to it."),
        ],
        "example": "It was cruel to laugh at his mistake.",
    },
    "dark": {
        "phonetic": "dɑːk",
        "senses": [
            ("adj", "黑暗的；光线不足、难以看清的", "Having little or no light."),
            ("adj", "深色的；颜色接近黑色的", "Deep in colour and relatively close to black."),
        ],
        "example": "The path gets dark before the road does.",
    },
    "dead": {
        "phonetic": "ded",
        "senses": [
            ("adj", "死的；曾经有生命而现在生命已终止的", "No longer alive."),
            ("adj", "失灵的；电池耗尽或设备不工作的", "Without power or no longer functioning."),
        ],
        "example": "The gardener cut away the dead branches.",
    },
    "dear": {
        "phonetic": "dɪə",
        "senses": [
            ("adj", "亲爱的、珍爱的；感情上十分重视的", "Loved and valued deeply."),
            ("adj", "昂贵的；价格偏高的，常见于英式用法", "Expensive, especially in British usage."),
        ],
        "example": "She's a dear friend of my grandmother's.",
    },
    "delicate": {
        "phonetic": "ˈdelɪkət",
        "senses": [
            ("adj", "脆弱的、精细的；容易受损、需要小心处理的", "Easily damaged and requiring careful handling."),
            ("adj", "微妙的；需要谨慎措辞或处理的", "Requiring tact or careful judgement."),
        ],
        "example": "Wrap the delicate cups separately.",
    },
    "different": {
        "phonetic": "ˈdɪfrənt",
        "senses": [
            ("adj", "不同的；与其他对象在某方面有区别的", "Not the same as another in some respect."),
        ],
        "example": "The return bus takes a different route.",
    },
    "dirty": {
        "phonetic": "ˈdɜːti",
        "senses": [
            ("adj", "脏的；表面沾有泥土或其他污物的", "Marked or covered with dirt."),
        ],
        "example": "Leave the dirty boots outside.",
    },
    "dry": {
        "phonetic": "draɪ",
        "senses": [
            ("adj", "干的、干燥的；几乎没有水分的", "Containing little or no moisture."),
            ("v", "晾干、擦干；使水分消失", "Remove moisture or become free of it."),
        ],
        "example": "Store the flour in a dry cupboard.",
    },
    "false": {
        "phonetic": "fɔːls",
        "senses": [
            ("adj", "错误的、不实的；与事实不符的", "Incorrect or contrary to fact."),
            ("adj", "假的；仿制以代替真品的", "Artificial or made to resemble the real thing."),
        ],
        "example": "The rumour turned out to be false.",
    },
    "feeble": {
        "phonetic": "ˈfiːbəl",
        "senses": [
            ("adj", "微弱的、无力的；缺乏力气、亮度或效果的", "Lacking strength, intensity, or effectiveness."),
        ],
        "example": "The torch gave off a feeble glow.",
    },
    "female": {
        "phonetic": "ˈfiːmeɪl",
        "senses": [
            ("adj", "雌性的、女性的；属于雌性生物类别的", "Belonging to the sex typically producing egg cells."),
        ],
        "example": "The female bird returned to the nest.",
    },
    "foolish": {
        "phonetic": "ˈfuːlɪʃ",
        "senses": [
            ("adj", "愚蠢的、欠考虑的；表现出判断不当的", "Showing poor judgement or a lack of sense."),
        ],
        "example": "It was foolish to leave the map behind.",
    },
    "future": {
        "phonetic": "ˈfjuːtʃə",
        "senses": [
            ("adj", "未来的；将在以后出现或适用于以后的", "Expected to exist or happen later."),
            ("n", "将来；现在之后的时间", "The time that lies ahead."),
        ],
        "example": "Save the receipt for future reference.",
    },
    "green": {
        "phonetic": "ɡriːn",
        "senses": [
            ("adj", "绿色的；呈现类似草叶的颜色", "Having a colour like that of grass."),
            ("adj", "环保的；注重减少环境损害的", "Intended to reduce environmental harm."),
        ],
        "example": "Press the green button to begin.",
    },
    "ill": {
        "phonetic": "ɪl",
        "senses": [
            ("adj", "生病的；身体不适或患有疾病的", "Unwell or affected by disease."),
        ],
        "example": "I stayed at home because I felt ill.",
    },
    "last": {
        "phonetic": "lɑːst",
        "senses": [
            ("adj", "最后的；在一组或一连串事物中排末位的", "Coming after all others in a series."),
            ("adj", "上一个的；紧邻现在之前的", "Belonging to the preceding period."),
            ("v", "持续；维持一定时间", "Continue for a period of time."),
        ],
        "example": "We caught the last ferry of the day.",
    },
    "late": {
        "phonetic": "leɪt",
        "senses": [
            ("adj", "迟到的、延误的；晚于预定或惯常时间的", "Arriving or occurring after the expected time."),
            ("adv", "晚、迟；在较晚或超过约定的时间", "After the usual or agreed time."),
        ],
        "example": "The late train meant we missed the bus.",
    },
    "left": {
        "phonetic": "left",
        "senses": [
            ("adj", "左边的；面朝前方时与右侧相对的", "On the side opposite the right."),
            ("adv", "向左边；朝左侧方向", "Towards the left-hand side."),
        ],
        "example": "The left pocket has a zip.",
    },
    "loose": {
        "phonetic": "luːs",
        "senses": [
            ("adj", "松的；固定不牢或贴合不紧的", "Not firmly attached or not fitting tightly."),
        ],
        "example": "One of the handles feels loose.",
    },
    "loud": {
        "phonetic": "laʊd",
        "senses": [
            ("adj", "响亮的；音量大、容易听到的", "Producing or having a high volume of sound."),
        ],
        "example": "A loud bang startled the dog.",
    },
    "low": {
        "phonetic": "ləʊ",
        "senses": [
            ("adj", "低的；在位置、高度或程度上较小的", "Near the ground or below the usual level."),
            ("adj", "低沉的；声音频率较低的", "Having a relatively low pitch."),
        ],
        "example": "Watch out for the low beam.",
    },
    "mixed": {
        "phonetic": "mɪkst",
        "senses": [
            ("adj", "混合的；含有不同种类或相互矛盾成分的", "Containing different kinds or conflicting elements."),
        ],
        "example": "I had mixed feelings about leaving.",
    },
    "narrow": {
        "phonetic": "ˈnærəʊ",
        "senses": [
            ("adj", "狭窄的；从一侧到另一侧距离较小的", "Measuring little from side to side."),
            ("v", "缩小；使范围或宽度变小", "Reduce the width or range of something."),
        ],
        "example": "The van just fitted through the narrow gate.",
    },
    "old": {
        "phonetic": "əʊld",
        "senses": [
            ("adj", "老的、古老的；存在或使用了很长时间的", "Having lived, existed, or been used for a long time."),
            ("adj", "原来的、以前的；现在已更换的", "Former or previously used."),
        ],
        "example": "The old clock still keeps good time.",
    },
    "opposite": {
        "phonetic": "ˈɒpəzɪt",
        "senses": [
            ("adj", "对面的；位于另一侧、彼此相对的", "Situated across from or facing something."),
            ("n", "反面、相反的人或事物", "Something completely contrary to another."),
            ("prep", "在……对面；与某处隔开而相向", "Across from a particular place."),
        ],
        "example": "The bus leaves from the opposite side of the road.",
    },
    "public": {
        "phonetic": "ˈpʌblɪk",
        "senses": [
            ("adj", "公共的；供一般公众使用或面向全社会的", "Available to or concerning people generally."),
            ("n", "公众；作为整体的一般民众，常与 the 连用", "The people of a community considered together."),
        ],
        "example": "The town has a free public swimming pool.",
    },
    "rough": {
        "phonetic": "rʌf",
        "senses": [
            ("adj", "粗糙的；表面凹凸不平或触感不光滑的", "Uneven or coarse to the touch."),
            ("adj", "粗略的；尚未精确计算或打磨的", "Approximate or not yet refined."),
        ],
        "example": "The rough brick scratched my hand.",
    },
    "sad": {
        "phonetic": "sæd",
        "senses": [
            ("adj", "难过的；因损失、失望或同情而不快乐的", "Unhappy because of loss, disappointment, or sympathy."),
        ],
        "example": "I felt sad when the old cinema closed.",
    },
    "safe": {
        "phonetic": "seɪf",
        "senses": [
            ("adj", "安全的；受到保护或发生伤害的风险低的", "Protected from harm or unlikely to cause danger."),
            ("n", "保险柜；用于存放贵重物品的坚固锁柜", "A strong locked container for valuables."),
        ],
        "example": "Keep the spare key in a safe place.",
    },
    "secret": {
        "phonetic": "ˈsiːkrɪt",
        "senses": [
            ("adj", "秘密的；有意不让多数人知道的", "Deliberately kept from general knowledge."),
            ("n", "秘密；未向他人公开的信息", "Information deliberately kept private."),
        ],
        "example": "They arranged a secret rehearsal for the surprise concert.",
    },
    "short": {
        "phonetic": "ʃɔːt",
        "senses": [
            ("adj", "短的；长度、持续时间或距离较小的", "Limited in length, duration, or distance."),
            ("adj", "不足的；short of 表示缺少所需数量", "Having less of something than is needed."),
        ],
        "example": "There's a short path through the park.",
    },
    "shut": {
        "phonetic": "ʃʌt",
        "senses": [
            ("adj", "关闭的；门窗等处于合拢状态的", "Closed so that an opening is blocked."),
            ("v", "关上；使开口闭合", "Move a door or lid into a closed position."),
        ],
        "example": "Keep the garden gate shut.",
    },
    "simple": {
        "phonetic": "ˈsɪmpəl",
        "senses": [
            ("adj", "简单的；结构不复杂、易于理解或操作的", "Easy to understand or do because it has few complications."),
        ],
        "example": "The lock has a simple release mechanism.",
    },
    "slow": {
        "phonetic": "sləʊ",
        "senses": [
            ("adj", "缓慢的；移动、变化或完成所需时间较长的", "Moving or progressing at a low speed."),
            ("v", "减慢；使速度下降", "Reduce speed or become less rapid."),
        ],
        "example": "Traffic was slow near the bridge.",
    },
    "small": {
        "phonetic": "smɔːl",
        "senses": [
            ("adj", "小的；尺寸、数量或规模低于通常水平的", "Limited in size, number, or scale."),
        ],
        "example": "We share a small kitchen.",
    },
    "soft": {
        "phonetic": "sɒft",
        "senses": [
            ("adj", "柔软的；受压时容易变形、触感不硬的", "Yielding easily to pressure."),
            ("adj", "轻柔的；声音不响或不刺耳的", "Quiet or gentle in sound."),
        ],
        "example": "Place a soft cloth under the glass.",
    },
    "solid": {
        "phonetic": "ˈsɒlɪd",
        "senses": [
            ("adj", "固态的；在通常条件下能保持自身形状的", "Having a definite shape rather than flowing freely."),
            ("adj", "实心的；内部没有空腔的", "Filled throughout without a hollow centre."),
            ("n", "固体；处于固态的物质", "A substance in the solid state."),
        ],
        "example": "The lake surface looked solid but was unsafe.",
    },
    "special": {
        "phonetic": "ˈspeʃəl",
        "senses": [
            ("adj", "特别的、专用的；与通常情况不同或为特定目的准备的", "Distinctive or intended for a particular purpose."),
        ],
        "example": "We need a special tool to open the case.",
    },
    "strange": {
        "phonetic": "streɪndʒ",
        "senses": [
            ("adj", "奇怪的、陌生的；出乎意料或不熟悉的", "Unusual, unexpected, or unfamiliar."),
        ],
        "example": "A strange tapping sound came from the radiator.",
    },
    "thin": {
        "phonetic": "θɪn",
        "senses": [
            ("adj", "薄的；两个相对表面之间距离很小的", "Having little distance between opposite surfaces."),
            ("adj", "稀薄的；浓度或密度低的", "Low in density or concentration."),
        ],
        "example": "Cut the cucumber into thin slices.",
    },
    "white": {
        "phonetic": "waɪt",
        "senses": [
            ("adj", "白色的；颜色类似雪或白纸的", "Having a colour like that of fresh snow."),
        ],
        "example": "Write the labels on white paper.",
    },
    "wrong": {
        "phonetic": "rɒŋ",
        "senses": [
            ("adj", "错误的；与事实、要求或正确选择不符的", "Incorrect or unsuitable for the intended purpose."),
            ("adj", "不正当的；违背道德或公正规则的", "Contrary to what is fair or morally acceptable."),
        ],
        "example": "I got off at the wrong stop.",
    },
}

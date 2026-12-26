"""
Curated natural everyday bilingual examples for Irregular Verbs (Part 2: 106–201, pay–write).
Format: word -> { tense_key: (en_sentence, zh_sentence, cue_phrase) }
"""

EXAMPLES_PART2: dict[str, dict[str, tuple[str, str, str]]] = {
    "pay": {
        "base": ("I usually pay for groceries with my phone.", "我平时买菜都用手机付款。", "usually"),
        "past": ("She paid the rent two days early this month.", "她这个月提前两天交了房租。", "this month"),
        "pp": ("Have you paid the electricity bill yet?", "你交电费了吗？", "Have"),
    },
    "prove": {
        "base": ("Clear data can prove whether a theory really works.", "清晰的数据能够证明一个理论是否真的有效。", "can"),
        "past": ("The experiment proved our earlier assumption completely right.", "这次实验证明我们之前的假设完全正确。", "completely"),
        "pp": ("This simple study method has proven effective for beginners.", "这种简单的学习方法已被证明对初学者很有效。", "has"),
    },
    "put": {
        "base": ("Please put the milk back in the fridge.", "请把牛奶放回冰箱里。", "Please"),
        "past": ("He put his keys on the hall table last night.", "他昨晚把钥匙放在玄关桌上了。", "last night"),
        "pp": ("She has put a lot of effort into this project.", "她在这个项目上投入了大量心血。", "has"),
    },
    "quit": {
        "base": ("Many smokers try to quit for the sake of their health.", "许多吸烟者为了健康努力戒烟。", "to"),
        "past": ("He quit his noisy city job last spring to freelance.", "他去年春天辞去了喧闹的城市工作，开始自由职业。", "last spring"),
        "pp": ("She has completely quit drinking sugary sodas this year.", "她今年已经彻底戒掉了含糖汽水。", "has"),
    },
    "read": {
        "base": ("I read twenty pages every night before sleep.", "我每晚睡前读二十页书。", "every night"),
        "past": ("She read the entire novel last weekend.", "她上周末把整本小说都读完了。", "last weekend"),
        "pp": ("Have you read this book yet?", "你读过这本书了吗？", "Have"),
    },
    "rebuild": {
        "base": ("Communities work together to rebuild after natural disasters.", "自然灾害过后，社区居民齐心协力重建家园。", "to"),
        "past": ("They rebuilt the old stone bridge after the flood.", "洪水过后，他们重建了那座古老的石桥。", "after"),
        "pp": ("The historic theater has been completely rebuilt this year.", "这座历史悠久的剧院今年已经彻底重建完毕。", "has been"),
    },
    "redo": {
        "base": ("If the layout looks messy, we can easily redo it.", "如果排版看起来乱，我们可以轻松重做一遍。", "can"),
        "past": ("She redid the cover slide yesterday to match the new logo.", "她昨天重做了封面页以匹配新标志。", "yesterday"),
        "pp": ("They have redone the kitchen cabinets in light oak.", "他们把厨房橱柜重新换成了浅色橡木风格。", "have"),
    },
    "remake": {
        "base": ("Studios often remake classic films for younger audiences.", "制片厂经常为年轻观众翻拍经典电影。", "often"),
        "past": ("The director remade the famous mystery movie in 2018.", "那位导演在 2018 年翻拍了那部著名的悬疑片。", "in 2018"),
        "pp": ("That beloved animated story has been remade twice already.", "那个深受喜爱的动画故事已经被翻拍过两次了。", "has been"),
    },
    "repay": {
        "base": ("I promise to repay the loan by the end of this month.", "我保证在这个月底前还清这笔借款。", "to"),
        "past": ("He repaid every dollar he borrowed last week.", "他上周还清了借来的每一块钱。", "last week"),
        "pp": ("She has finally repaid all of her student loans.", "她终于还清了所有的助学贷款。", "has finally"),
    },
    "reset": {
        "base": ("Try to reset the router if the Wi-Fi stops working.", "如果 Wi-Fi 断网了，试着重启一下路由器。", "to"),
        "past": ("I reset my account password yesterday after getting an alert.", "收到安全提醒后，我昨天重置了账户密码。", "yesterday"),
        "pp": ("The technician has reset the machine back to factory defaults.", "技术员已经把这台机器恢复了出厂设置。", "has"),
    },
    "retell": {
        "base": ("Grandparents love to retell stories from their youth.", "祖父母们喜欢反复讲述他们年轻时的故事。", "to"),
        "past": ("She retold the fairy tale in her own lively words.", "她用自己生动的语言重新讲述了这个童话故事。", "in her own"),
        "pp": ("This classic legend has been retold in dozens of languages.", "这个经典传说已被用几十种语言重新演绎过。", "has been"),
    },
    "rewrite": {
        "base": ("Good writers often rewrite their opening paragraph several times.", "优秀的作者经常把开头段落重写好几遍。", "often"),
        "past": ("He rewrote the entire essay last night to make it clearer.", "他昨晚把整篇论文重写了一遍，让表述更清晰。", "last night"),
        "pp": ("The team has rewritten the core module for better speed.", "团队为了提升速度已经重写了核心模块。", "has"),
    },
    "rid": {
        "base": ("Opening the windows helps rid the room of cooking smells.", "开窗有助于驱散房间里的油烟味。", "helps"),
        "past": ("The gardener rid the patio of stubborn weeds yesterday.", "园丁昨天清除了露台上顽固的杂草。", "yesterday"),
        "pp": ("We have finally rid the old attic of dust and clutter.", "我们终于把旧阁楼里的灰尘和杂物清理干净了。", "have finally"),
    },
    "ride": {
        "base": ("I ride my bicycle to the subway station every morning.", "我每天早上骑自行车去地铁站。", "every morning"),
        "past": ("We rode horses along a quiet mountain trail last Sunday.", "我们上周日沿着安静的山路骑了马。", "last Sunday"),
        "pp": ("She has ridden on a high-speed train many times.", "她已经坐过很多次高铁了。", "has"),
    },
    "ring": {
        "base": ("Church bells ring across the town every Sunday morning.", "每周日清晨，教堂的钟声都会响彻全镇。", "every Sunday"),
        "past": ("My alarm clock rang loudly at six this morning.", "今天早上六点，我的闹钟大声响了起来。", "this morning"),
        "pp": ("The school bell has already rung, so let's hurry inside.", "上课铃已经响了，我们快进教室吧。", "has already"),
    },
    "rise": {
        "base": ("The sun rises early over the eastern hills in summer.", "夏天太阳很早就会从东边的山丘升起。", "in summer"),
        "past": ("Fresh bread prices rose slightly at the bakery last month.", "上个月面包店的新鲜面包价格小幅上涨了。", "last month"),
        "pp": ("Average temperatures have risen noticeably over the past decade.", "过去十年里，平均气温明显上升了。", "have"),
    },
    "run": {
        "base": ("I run five kilometers in the park every morning.", "我每天早上在公园里跑五公里。", "every morning"),
        "past": ("She ran to catch the last bus last night.", "她昨晚一路小跑去赶末班公交车。", "last night"),
        "pp": ("He has run three full marathons since college.", "大学以来他已经跑过三次全程马拉松了。", "has"),
    },
    "saw": {
        "base": ("Carpenters saw thick oak planks into neat shelves.", "木匠把厚橡木板锯成整齐的隔板。", "into"),
        "past": ("He sawed the fallen tree branch into firewood yesterday.", "他昨天把折断的树枝锯成了柴火。", "yesterday"),
        "pp": ("The wooden boards have already been sawn to the exact length.", "这些木板已经按精确长度锯好了。", "have already been"),
    },
    "say": {
        "base": ("People always say that practice makes perfect.", "人们常说熟能生巧。", "always"),
        "past": ("She said goodbye and waved from the train window.", "她道了别，从火车窗口向我们挥手。", "and"),
        "pp": ("He has never said an unkind word about anyone.", "他从未说过任何人的坏话。", "has never"),
    },
    "see": {
        "base": ("You can see the whole city from this hilltop.", "从这座山顶你可以俯瞰整座城市。", "can"),
        "past": ("We saw a wonderful movie at the cinema last night.", "我们昨晚在电影院看了一部很棒的电影。", "last night"),
        "pp": ("Have you seen my car keys anywhere in the house?", "你在屋里哪里看到我的车钥匙了吗？", "Have"),
    },
    "seek": {
        "base": ("Smart learners seek feedback whenever they feel stuck.", "聪明的学者在卡壳时总会主动寻求反馈。", "whenever"),
        "past": ("They sought shelter under a bridge during the sudden downpour.", "突降暴雨时，他们在一座桥下躲了雨。", "during"),
        "pp": ("She has sought advice from several experienced mentors.", "她已经向好几位经验丰富的导师征求了建议。", "has"),
    },
    "sell": {
        "base": ("Local farmers sell fresh strawberries here every weekend.", "当地果农每周末都在这里卖新鲜草莓。", "every weekend"),
        "past": ("He sold his old guitar online last Friday.", "他上周五在网上卖掉了自己的旧吉他。", "last Friday"),
        "pp": ("All tickets for Saturday's concert have been sold out.", "周六音乐会的门票已经全部售罄。", "have been"),
    },
    "send": {
        "base": ("Please send me the updated slides before noon.", "请在中午前把更新后的幻灯片发给我。", "Please"),
        "past": ("She sent a postcard to her parents from Kyoto yesterday.", "她昨天从京都给父母寄了一张明信片。", "yesterday"),
        "pp": ("I have already sent out all the meeting invitations.", "我已经把所有会议邀请都发出去了。", "have already"),
    },
    "set": {
        "base": ("I always set my alarm for six thirty on weekdays.", "我工作日总是把闹钟定在六点半。", "always"),
        "past": ("She set the warm teapot carefully on the wooden tray.", "她把温热的茶壶小心放在木托盘上。", "carefully"),
        "pp": ("The athlete has set a brand-new world record today.", "这位运动员今天创造了一项全新的世界纪录。", "has"),
    },
    "sew": {
        "base": ("My mother taught me how to sew a loose button.", "我妈妈教过我怎么缝松掉的纽扣。", "to"),
        "past": ("She sewed a cute patch onto the torn backpack yesterday.", "她昨天在破了的背包上缝了一块可爱的补丁。", "yesterday"),
        "pp": ("The hem of the dress has been neatly sewn by hand.", "这条裙子的裙边已经用手工整齐地缝好了。", "has been"),
    },
    "shake": {
        "base": ("Please shake the juice bottle well before opening it.", "打开果汁瓶前请先充分摇匀。", "Please"),
        "past": ("They smiled and shook hands warmly after the match.", "比赛结束后，他们微笑着热情握手。", "after"),
        "pp": ("The unexpected news has shaken everyone in the office.", "这个意外的消息让办公室里的每个人都很震惊。", "has"),
    },
    "shall": {
        "base": ("Shall we take a short walk after lunch today?", "我们今天午饭后去散一会儿步好吗？", "today"),
        "past": ("You should drink plenty of water during hot weather.", "炎热天气里你应该多喝水。", "during"),
    },
    "shed": {
        "base": ("Many trees shed their leaves before winter arrives.", "许多树木会在冬天来临前落叶。", "before"),
        "past": ("She shed tears of joy when her daughter graduated.", "女儿毕业时，她流下了喜悦的泪水。", "when"),
        "pp": ("The new documentary has shed light on ocean conservation.", "这部新纪录片让人们对海洋保护有了新的认识。", "has"),
    },
    "shine": {
        "base": ("Bright stars shine clearly in the desert night sky.", "明亮的星星在沙漠夜空中清晰闪烁。", "clearly"),
        "past": ("The warm sun shone through the bedroom window this morning.", "今天早上温暖的阳光透过卧室窗户照了进来。", "this morning"),
        "pp": ("Her kindness has shone through every difficult moment.", "她的善良在每一个艰难时刻都熠熠生辉。", "has"),
    },
    "shoot": {
        "base": ("Wildlife photographers shoot quietly from hidden tents.", "野生动物摄影师会在隐蔽帐篷里安静拍摄。", "quietly"),
        "past": ("He shot a great video of the sunrise yesterday morning.", "他昨天早上拍了一段很棒的日出视频。", "yesterday"),
        "pp": ("The entire short film was shot in just four days.", "整部短片只用了四天就拍摄完成了。", "was"),
    },
    "show": {
        "base": ("Can you show me how this coffee machine works?", "你能教我一下这台咖啡机怎么用吗？", "Can"),
        "past": ("He showed us around the new campus yesterday afternoon.", "昨天下午他带我们参观了新校园。", "yesterday"),
        "pp": ("Recent studies have shown that sleep improves memory.", "近期研究表明，睡眠有助于提高记忆力。", "have"),
    },
    "shrink": {
        "base": ("Wool sweaters can shrink if you wash them in hot water.", "羊毛衫如果用热水洗可能会缩水。", "if"),
        "past": ("My cotton T-shirt shrank slightly in the dryer yesterday.", "我的纯棉 T 恤昨天在烘干机里稍微缩水了。", "yesterday"),
        "pp": ("The mountain glacier has shrunk noticeably over the last twenty years.", "过去二十年里，这座高山冰川明显缩小了。", "has"),
    },
    "shut": {
        "base": ("Please shut the window before the cold wind blows in.", "趁冷风还没灌进来，请把窗户关上。", "Please"),
        "past": ("He shut his laptop and went straight to bed last night.", "昨晚他合上笔记本电脑就直接上床睡觉了。", "last night"),
        "pp": ("All the downtown shops have already shut for the holiday.", "市中心所有商店都已经因为放假关门了。", "have already"),
    },
    "sing": {
        "base": ("We always sing a birthday song before cutting the cake.", "切蛋糕前我们总是先唱生日歌。", "always"),
        "past": ("She sang a classic folk song at the party last night.", "昨晚派对上她唱了一首经典民谣。", "last night"),
        "pp": ("He has sung in the community choir for five years.", "他在社区合唱团已经唱了五年了。", "has"),
    },
    "sink": {
        "base": ("Heavy stones sink quickly to the bottom of the pond.", "沉重的石头会很快沉到池塘底部。", "quickly"),
        "past": ("The wooden rowboat slowly sank after hitting a sharp rock.", "木划艇撞上尖石后慢慢沉了下去。", "after"),
        "pp": ("The afternoon sun has already sunk behind the western hills.", "午后的太阳已经沉落到西山后面了。", "has already"),
    },
    "sit": {
        "base": ("Please sit wherever you feel most comfortable.", "请随便找个你觉得最舒服的位置坐。", "Please"),
        "past": ("We sat by the window and watched the rain yesterday.", "我们昨天坐在窗边看雨。", "yesterday"),
        "pp": ("He has sat at his desk writing code for three hours.", "他已经坐在书桌前写了三个小时代码了。", "has"),
    },
    "slay": {
        "base": ("Brave heroes slay dragons in many classic fantasy tales.", "在许多经典奇幻故事里，勇敢的英雄会屠龙。", "in many"),
        "past": ("In the ancient myth, the knight slew the fierce monster.", "在古老的神话里，骑士斩杀了凶猛的怪兽。", "In the ancient myth"),
        "pp": ("According to the legend, the dragon was slain centuries ago.", "据传说，那条恶龙在几个世纪前就被斩杀了。", "was"),
    },
    "sleep": {
        "base": ("Adults usually need to sleep seven to eight hours nightly.", "成年人每晚通常需要睡七到八个小时。", "usually"),
        "past": ("I slept deeply for nine straight hours last night.", "我昨晚一口气沉沉地睡了九个小时。", "last night"),
        "pp": ("She has barely slept since the baby was born.", "自从宝宝出生以来，她几乎没怎么睡过整觉。", "has"),
    },
    "slide": {
        "base": ("Kids love to slide down the snowy hill on sleds.", "孩子们喜欢坐雪橇从雪坡上滑下来。", "to"),
        "past": ("The glass cup slid across the wet counter yesterday.", "昨天那个玻璃杯在湿台面上滑了出去。", "yesterday"),
        "pp": ("The glass door has slid smoothly open on its track.", "玻璃门沿着轨道顺滑地打开了。", "has"),
    },
    "sling": {
        "base": ("Hikers usually sling a light pack over one shoulder.", "徒步者通常会把轻便背包甩到一侧肩上。", "usually"),
        "past": ("He slung his jacket over his shoulder and walked out.", "他把外套甩到肩上走了出去。", "and"),
        "pp": ("A colorful hammock has been slung between the two palm trees.", "两棵棕榈树之间挂起了一张色彩鲜艳的吊床。", "has been"),
    },
    "slit": {
        "base": ("Use a letter opener to slit the envelope neatly.", "用拆信刀把信封整齐地划开。", "to"),
        "past": ("She slit the tape on the delivery box with scissors yesterday.", "她昨天用剪刀划开了快递箱上的胶带。", "yesterday"),
        "pp": ("The tailor has slit the side seam for easier movement.", "裁缝在侧缝开了叉，方便走动。", "has"),
    },
    "smell": {
        "base": ("Freshly baked bread always smells wonderful in the morning.", "清晨刚出炉的面包总是香气扑鼻。", "always"),
        "past": ("We smelled wood smoke coming from the cabin last night.", "昨晚我们闻到木屋飘来的柴火烟味。", "last night"),
        "pp": ("I have never smelled roses quite as sweet as these.", "我从未闻过像这样香甜的玫瑰。", "have never"),
    },
    "sow": {
        "base": ("Farmers sow wheat seeds in early spring each year.", "农民每年早春都会播撒小麦种子。", "each year"),
        "past": ("She sowed sunflower seeds along the garden fence last month.", "她上个月沿着花园栅栏播下了向日葵种子。", "last month"),
        "pp": ("The whole hillside has been sown with wildflowers.", "整片山坡都已经播撒了野花种子。", "has been"),
    },
    "speak": {
        "base": ("Please speak a little more slowly so everyone can follow.", "请说稍微慢一点，好让大家都能听懂。", "Please"),
        "past": ("She spoke confidently in front of three hundred people yesterday.", "她昨天在三百人面前自信地发表了演讲。", "yesterday"),
        "pp": ("I have already spoken to the manager about your request.", "我已经就你的请求跟经理谈过了。", "have already"),
    },
    "speed": {
        "base": ("Never speed on wet roads during a heavy rainstorm.", "暴雨天路面湿滑时千万不要超速行驶。", "Never"),
        "past": ("The ambulance sped quickly through the evening traffic yesterday.", "救护车昨天在晚高峰车流中疾驰而过。", "yesterday"),
        "pp": ("New fiber lines have sped up our internet connection dramatically.", "新的光纤线路大大加快了我们的网速。", "have"),
    },
    "spell": {
        "base": ("How do you spell your last name in English?", "你的姓氏用英语怎么拼写？", "How"),
        "past": ("He spelled every single word right in the quiz yesterday.", "他在昨天的测验里把每一个单词都拼对了。", "yesterday"),
        "pp": ("Your name has been spelled wrong on the boarding pass.", "登机牌上把你的名字拼错了。", "has been"),
    },
    "spend": {
        "base": ("I try to spend at least thirty minutes reading daily.", "我尽量每天花至少三十分钟阅读。", "daily"),
        "past": ("We spent a relaxing weekend at a lakeside cabin.", "我们在湖边木屋度过了一个轻松的周末。", "at a lakeside cabin"),
        "pp": ("She has spent two years learning to play the cello.", "她已经花了两年时间学习拉大提琴。", "has"),
    },
    "spin": {
        "base": ("Wind turbines spin steadily along the breezy coastline.", "风力涡轮机在多风的海岸线上稳定旋转。", "steadily"),
        "past": ("The ice skater spun gracefully in the center of the rink.", "滑冰运动员在冰场中央优雅地旋转。", "gracefully"),
        "pp": ("A spider has spun a delicate web outside the window.", "一只蜘蛛在窗外织出了一张精致的网。", "has"),
    },
    "spit": {
        "base": ("Please do not spit on the sidewalk or in public parks.", "请不要在人行道或公园里随地吐痰。", "Please"),
        "past": ("The toddler spat out the sour lemon slice immediately.", "小宝宝立刻把酸柠檬片吐了出来。", "immediately"),
        "pp": ("The old campfire has spat tiny sparks into the night air.", "篝火向夜空中迸出了一点点火星。", "has"),
    },
    "split": {
        "base": ("Friends often split the restaurant bill equally after dinner.", "朋友们聚餐后经常平摊餐费。", "often"),
        "past": ("We split the large pizza into eight slices last night.", "昨晚我们把大披萨分成了八块。", "last night"),
        "pp": ("The heavy snow has split a thick branch on the pine tree.", "大雪把松树上一根粗树枝压裂了。", "has"),
    },
    "spoil": {
        "base": ("Fresh milk will spoil quickly if left outside the fridge.", "鲜牛奶放在冰箱外面很快就会变质。", "quickly"),
        "past": ("Sudden rain spoiled our outdoor picnic plan last Saturday.", "上周六突如其来的大雨搅黄了我们的户外野餐计划。", "last Saturday"),
        "pp": ("Don't tell me the ending, or you will have spoiled the movie.", "别告诉我结局，不然你就把电影剧透光了。", "have"),
    },
    "spread": {
        "base": ("I like to spread peanut butter on warm toast.", "我喜欢把花生酱涂在温热的吐司上。", "on"),
        "past": ("News of the festival spread quickly across the whole town.", "节日的消息很快传遍了整个小镇。", "quickly"),
        "pp": ("They have spread a large blanket across the green grass.", "他们在绿草地上铺开了一条大毯子。", "have"),
    },
    "spring": {
        "base": ("Fresh flowers spring up everywhere once April arrives.", "一到四月，鲜花就会在各处竞相绽放。", "once"),
        "past": ("The cat sprang swiftly onto the kitchen counter yesterday.", "那只猫昨天敏捷地跃上了厨房台面。", "yesterday"),
        "pp": ("Several cozy cafes have sprung up along this quiet street.", "这条安静的街道旁冒出了好几家温馨的咖啡馆。", "have"),
    },
    "stand": {
        "base": ("Please stand behind the yellow line while waiting.", "候车时请站在黄线后面。", "Please"),
        "past": ("We stood in line for twenty minutes to buy coffee yesterday.", "我们昨天排了二十分钟队买咖啡。", "yesterday"),
        "pp": ("That old clock tower has stood in the square for a century.", "那座老钟楼已经在广场上矗立了一个世纪。", "has"),
    },
    "steal": {
        "base": ("Hungry seagulls sometimes steal snacks right off picnic tables.", "饥饿的海鸥有时会直接从野餐桌上叼走零食。", "sometimes"),
        "past": ("Someone stole his unlocked bike outside the gym yesterday.", "昨天有人在健身房外偷走了他没上锁的自行车。", "yesterday"),
        "pp": ("My wallet was stolen on a crowded bus last month.", "我上个月在拥挤的公交车上钱包被偷了。", "was"),
    },
    "stick": {
        "base": ("Wet snow sticks easily to your winter boots.", "湿雪很容易粘在冬靴上。", "easily"),
        "past": ("She stuck a bright reminder note on her monitor yesterday.", "她昨天在显示器上贴了一张醒目的便利贴。", "yesterday"),
        "pp": ("We have been stuck in heavy highway traffic for an hour.", "我们已经在拥堵的高速公路上堵了一个小时了。", "have been"),
    },
    "sting": {
        "base": ("Honeybees only sting when they feel threatened.", "蜜蜂只有在感到受到威胁时才会蜇人。", "only"),
        "past": ("A wasp stung his hand while he was picking apples.", "他摘苹果时被一只黄蜂蜇了手。", "while"),
        "pp": ("Have you ever been stung by a jellyfish at the beach?", "你在海边被水母蜇过吗？", "Have"),
    },
    "stink": {
        "base": ("Forgotten gym socks really stink after a few days.", "忘洗的运动袜放几天后真的很难闻。", "after"),
        "past": ("The old garbage bin stank terribly in the summer heat.", "夏日高温下那个旧垃圾桶散发出一股难闻的气味。", "in the summer"),
        "pp": ("That spoiled fish has stunk up the entire refrigerator.", "那条变质的鱼把整个冰箱都弄臭了。", "has"),
    },
    "stride": {
        "base": ("Confident speakers stride calmly onto the main stage.", "自信的演讲者会从容地大步走上主舞台。", "calmly"),
        "past": ("He strode briskly across the courtyard to greet his guests.", "他迈着轻快的大步穿过庭院去迎接客人。", "briskly"),
        "pp": ("She has stridden ahead of the pack since the second mile.", "从第二英里起，她就一直大步领先于大部队。", "has"),
    },
    "strike": {
        "base": ("Lightning can strike tall trees during a summer storm.", "夏季雷雨期间，闪电可能会击中高大的树木。", "during"),
        "past": ("A brilliant idea suddenly struck me in the shower this morning.", "今天早上洗澡时，我脑海里突然冒出一个绝妙的主意。", "this morning"),
        "pp": ("The coastal town has been struck by severe winds twice.", "这座海滨小镇已经两次遭到强风袭击。", "has been"),
    },
    "string": {
        "base": ("We usually string warm fairy lights across the balcony.", "我们通常会在阳台上拉起暖色调的小彩灯。", "usually"),
        "past": ("She strung small wooden beads into a bracelet yesterday.", "她昨天把小木珠串成了一条手链。", "yesterday"),
        "pp": ("Bright paper lanterns have been strung along the park path.", "公园小路两旁已经挂起了一串串明亮的纸灯笼。", "have been"),
    },
    "strive": {
        "base": ("We always strive to deliver clean and reliable software.", "我们始终力求交付简洁可靠的软件。", "always"),
        "past": ("She strove hard all semester to improve her spoken English.", "她整个学期都在努力提高自己的英语口语。", "all semester"),
        "pp": ("The team has striven for excellence since day one.", "团队从第一天起就一直追求卓越。", "has"),
    },
    "swear": {
        "base": ("Witnesses swear to tell the whole truth in court.", "证人在法庭上宣誓讲出全部事实。", "to"),
        "past": ("He swore he would never miss another morning flight.", "他发誓再也不会错过任何一班早班机。", "never"),
        "pp": ("She has sworn to keep our secret safe forever.", "她已经发誓永远替我们保守这个秘密。", "has"),
    },
    "sweep": {
        "base": ("I sweep the kitchen floor every evening after dinner.", "我每天晚饭后都会扫厨房地板。", "every evening"),
        "past": ("He swept all the dry leaves off the porch yesterday.", "他昨天把门廊上的干树叶全都扫干净了。", "yesterday"),
        "pp": ("The hallway has already been swept clean this morning.", "走廊今天早上已经打扫干净了。", "has already been"),
    },
    "swell": {
        "base": ("Mountain rivers swell quickly after heavy spring rains.", "春季大雨过后，山间河流会迅速涨水。", "after"),
        "past": ("His twisted ankle swelled up within ten minutes yesterday.", "他昨天扭伤的脚踝不到十分钟就肿了起来。", "yesterday"),
        "pp": ("Her sprained wrist has swollen slightly, so she applied ice.", "她扭伤的手腕有点肿，所以敷了冰袋。", "has"),
    },
    "swim": {
        "base": ("I swim in the community pool twice a week.", "我每周去社区泳池游两次泳。", "twice a week"),
        "past": ("We swam in the clear blue sea all afternoon yesterday.", "我们昨天整个下午都在清澈湛蓝的海里游泳。", "yesterday"),
        "pp": ("She has swum across that wide lake three times.", "她已经游过那片宽阔的湖面三次了。", "has"),
    },
    "swing": {
        "base": ("Children love to swing high in the neighborhood playground.", "孩子们喜欢在社区游乐场里荡高高的秋千。", "to"),
        "past": ("The heavy garden gate swung open in the wind last night.", "昨晚花园的大铁门被风吹开了。", "last night"),
        "pp": ("Public opinion has swung strongly in favor of green energy.", "公众舆论已经明显转向支持绿色能源。", "has"),
    },
    "take": {
        "base": ("I usually take the subway to work on rainy days.", "下雨天我通常坐地铁去上班。", "usually"),
        "past": ("She took dozens of photos during the mountain hike.", "她在山间徒步时拍了几十张照片。", "during"),
        "pp": ("He has taken good care of his grandfather's old watch.", "他一直把爷爷留下的旧手表保管得很好。", "has"),
    },
    "teach": {
        "base": ("My sister teaches high school math, and I teach music.", "我姐姐教高中数学，我教音乐。", "and"),
        "past": ("My uncle taught me how to swim when I was seven.", "我七岁时，叔叔教会了我游泳。", "when I was seven"),
        "pp": ("She has taught English in three different countries.", "她已经在三个不同的国家教过英语了。", "has"),
    },
    "tear": {
        "base": ("Be gentle, or you might tear the thin wrapping paper.", "轻一点，不然你可能会把薄包装纸撕破。", "might"),
        "past": ("He accidentally tore his jacket sleeve on a nail yesterday.", "他昨天不小心把外套袖子挂在钉子上撕破了。", "yesterday"),
        "pp": ("Several pages have been torn out of this old notebook.", "这本旧笔记本已经被撕掉了好几页。", "have been"),
    },
    "tell": {
        "base": ("Please tell me if you need any help carrying that.", "如果你需要帮忙搬那个，请告诉我。", "Please"),
        "past": ("She told us a hilarious story at dinner last night.", "昨晚吃晚饭时她给我们讲了个特别搞笑的故事。", "last night"),
        "pp": ("Have you told your parents about your new job yet?", "你把新工作的事告诉父母了吗？", "Have"),
    },
    "think": {
        "base": ("I think we should leave a bit earlier tomorrow morning.", "我觉得我们明天早上应该早点出发。", "tomorrow"),
        "past": ("She thought carefully before making her final decision.", "她在做最终决定之前认真思考了一番。", "before"),
        "pp": ("Have you ever thought about learning a third language?", "你有没有想过学一门第三语言？", "Have"),
    },
    "throw": {
        "base": ("Please throw empty plastic bottles into the recycling bin.", "请把空塑料瓶扔进回收箱。", "Please"),
        "past": ("He threw the ball high into the air for his dog.", "他把球高高抛向空中让他的狗去接。", "into"),
        "pp": ("Someone has accidentally thrown away the shopping receipt.", "有人不小心把购物小票扔掉了。", "has"),
    },
    "thrust": {
        "base": ("Swimmers thrust their arms forward with every stroke.", "游泳者每次划水都会把双臂向前推伸。", "with every"),
        "past": ("He thrust his cold hands deep into his coat pockets.", "他把冰凉的双手深深插进外套口袋里。", "deep"),
        "pp": ("The sudden crisis has thrust the young leader into the spotlight.", "这场突发危机把这位年轻的领导者推到了聚光灯下。", "has"),
    },
    "tread": {
        "base": ("Please tread carefully on the icy stone steps outside.", "外面石阶结了冰，请小心慢行。", "Please"),
        "past": ("He accidentally trod on a squeaky toy in the dark.", "他在黑暗中不小心踩到了一个会发声的玩具。", "in the dark"),
        "pp": ("Few hikers have ever trodden this remote northern trail.", "很少有徒步者踏足过这条偏远的北方山路。", "have ever"),
    },
    "undergo": {
        "base": ("All new bridges undergo strict safety checks before opening.", "所有新桥在通车前都要接受严格的安全检测。", "before"),
        "past": ("The old train station underwent a major renovation last year.", "这座老火车站去年进行了大规模翻新。", "last year"),
        "pp": ("Our neighborhood has undergone huge changes over the past decade.", "我们社区在过去十年里经历了巨大变化。", "has"),
    },
    "underlie": {
        "base": ("Strong trust and respect underlie every healthy partnership.", "稳固的信任与尊重是每段健康合作关系的基石。", "every"),
        "past": ("Several economic factors underlay the sudden housing boom.", "多种经济因素促成了当时的房地产热潮。", "the sudden"),
        "pp": ("Clear design principles have always underlain our product decisions.", "清晰的设计原则一直是我们产品决策的根基。", "have always"),
    },
    "understand": {
        "base": ("Do you understand how to solve this math problem?", "你明白这道数学题怎么解吗？", "Do"),
        "past": ("She understood the main idea after reading it once.", "她读了一遍就理解了大意。", "after"),
        "pp": ("I have never quite understood why he quit so suddenly.", "我一直不太明白他当时为什么辞职得那么突然。", "have never"),
    },
    "undertake": {
        "base": ("Universities often undertake long-term climate research projects.", "大学经常承担长期的气候研究项目。", "often"),
        "past": ("She undertook the challenging task of organizing the festival.", "她承担了筹办这场节日活动的艰巨任务。", "of"),
        "pp": ("The city has undertaken a five-year plan to plant more trees.", "这座城市已经启动了一项为期五年的植树计划。", "has"),
    },
    "undo": {
        "base": ("You can press Ctrl+Z to undo your last edit.", "你可以按 Ctrl+Z 撤销上一步编辑。", "can"),
        "past": ("He undid the tight knot patiently with his fingers.", "他耐心地用手指解开了那个死结。", "patiently"),
        "pp": ("One careless storm has undone weeks of garden work.", "一场暴风雨毁掉了好几周的园艺成果。", "has"),
    },
    "unwind": {
        "base": ("I like to unwind with soft music after a long day.", "忙碌了一天后，我喜欢听轻音乐放松身心。", "after"),
        "past": ("She unwound the tangled yarn slowly before knitting.", "开始织毛衣前，她慢慢解开了缠在一起的毛线。", "before"),
        "pp": ("We have finally unwound after a busy week of travel.", "忙碌出差了一周后，我们终于放松下来了。", "have finally"),
    },
    "uphold": {
        "base": ("Judges must uphold fairness and justice in every case.", "法官必须在每起案件中维护公平与正义。", "must"),
        "past": ("The supreme court upheld the earlier ruling last week.", "最高法院上周维持了此前的裁决。", "last week"),
        "pp": ("This family bakery has upheld its recipe for sixty years.", "这家家族烘焙店六十年来一直坚守着传统配方。", "has"),
    },
    "upset": {
        "base": ("Loud thunder can easily upset young pets at home.", "响亮的雷声很容易让家里的幼宠感到不安。", "can"),
        "past": ("The sudden flight delay upset our travel schedule yesterday.", "昨天的航班突然延误打乱了我们的行程安排。", "yesterday"),
        "pp": ("She was deeply upset by the harsh comment during the meeting.", "她在会议上被那句刻薄的评价深深刺痛了。", "was"),
    },
    "wake": {
        "base": ("I usually wake up before my alarm even rings.", "我通常在闹钟响之前就已经醒了。", "usually"),
        "past": ("He woke up early to catch the sunrise at the beach.", "他一大早醒来，去海边看日出。", "early"),
        "pp": ("Have you ever woken up in the middle of a vivid dream?", "你有没有在栩栩如生的梦境中途醒来过？", "Have"),
    },
    "wear": {
        "base": ("I always wear sunglasses when driving on sunny days.", "晴天开车时我总是戴着太阳镜。", "always"),
        "past": ("She wore a warm wool scarf to the winter market yesterday.", "她昨天去冬日集市时围了一条暖和的羊毛围巾。", "yesterday"),
        "pp": ("He has worn the same lucky watch for ten years.", "这块幸运手表他已经戴了十年了。", "has"),
    },
    "weave": {
        "base": ("Local artisans weave colorful baskets from natural bamboo.", "当地手艺人用天然竹子编织五颜六色的篮子。", "from"),
        "past": ("She wove a soft plaid blanket on her wooden loom.", "她在木织布机上织出了一条柔软的格子毯。", "on"),
        "pp": ("This fine linen scarf was hand-woven in a mountain village.", "这条精致的亚麻围巾是在一座山村里手工织成的。", "was"),
    },
    "weep": {
        "base": ("Touching movies sometimes make even quiet people weep.", "感人的电影有时连平时沉默寡言的人也会落泪。", "sometimes"),
        "past": ("She wept softly with relief when her lost dog returned.", "走丢的小狗回来时，她如释重负地轻声哭了出来。", "when"),
        "pp": ("He had wept silently before wiping his eyes and smiling.", "他默默流了会儿泪，然后擦干眼泪微笑起来。", "had"),
    },
    "wet": {
        "base": ("Please wet the sponge slightly before wiping the screen.", "擦屏幕前请先把海绵稍微沾湿。", "Please"),
        "past": ("The sudden splash from a passing car wet my shoes yesterday.", "昨天一辆路过的车溅起的水花弄湿了我的鞋子。", "yesterday"),
        "pp": ("The morning dew has wet all the grass in the courtyard.", "晨露把院子里的草全都打湿了。", "has"),
    },
    "will": {
        "base": ("I will call you as soon as the train arrives.", "火车一到站我就给你打电话。", "as soon as"),
        "past": ("He promised he would help us move the sofa on Sunday.", "他答应周日会帮我们搬沙发。", "promised"),
    },
    "win": {
        "base": ("Hard work and teamwork help a club win championships.", "刻苦训练与团队配合能帮助俱乐部赢得冠军。", "help"),
        "past": ("Our local choir won first prize at the regional contest.", "我们当地的合唱团在地区比赛中获得了一等奖。", "at"),
        "pp": ("She has won three national design awards since 2022.", "自 2022 年以来，她已经赢得了三项全国设计大奖。", "has"),
    },
    "wind": {
        "base": ("Narrow scenic roads wind gently up the green mountain.", "狭窄的观景公路沿着青山缓缓蜿蜒而上。", "gently"),
        "past": ("He carefully wound the vintage pocket watch before bed.", "睡前他小心地给那块复古怀表上了发条。", "before bed"),
        "pp": ("She has neatly wound the extension cord around the reel.", "她已经把延长线整齐地绕在了绕线盘上。", "has"),
    },
    "withdraw": {
        "base": ("You can withdraw cash from the ATM across the street.", "你可以从街对面的自动取款机取现金。", "can"),
        "past": ("He withdrew two hundred dollars before the weekend trip.", "周末旅行前他取了两百美元现金。", "before"),
        "pp": ("The injured player has withdrawn from tomorrow's tennis final.", "受伤的选手已经退出了明天的网球决赛。", "has"),
    },
    "withhold": {
        "base": ("Reviewers never withhold honest feedback when grading papers.", "审稿人在评阅论文时从不隐瞒坦诚的意见。", "never"),
        "past": ("The witness withheld a key detail during the first interview.", "证人在第一次问询中隐瞒了一个关键细节。", "during"),
        "pp": ("No important safety data has been withheld from the public.", "没有任何重要安全数据对公众隐瞒。", "has been"),
    },
    "withstand": {
        "base": ("Modern coastal buildings can withstand strong hurricane winds.", "现代沿海建筑能够抵御强烈的飓风。", "can"),
        "past": ("The sturdy tent withstood heavy rain all night long.", "那顶结实的帐篷一整晚都顶住了大雨。", "all night long"),
        "pp": ("This ancient stone wall has withstood centuries of harsh weather.", "这道古老的石墙经受住了数百年恶劣天气的考验。", "has"),
    },
    "wring": {
        "base": ("Please wring out the wet towel before hanging it up.", "把湿毛巾晾起来前请先拧干。", "Please"),
        "past": ("She wrung the rainwater out of her scarf by the door.", "她在门边把围巾里的雨水拧了出来。", "by the door"),
        "pp": ("He has wrung every drop of juice from the fresh lemons.", "他把新鲜柠檬里的每一滴汁都挤干了。", "has"),
    },
    "write": {
        "base": ("She likes to write notes by hand every day.", "她喜欢每天手写笔记。", "every day"),
        "past": ("He wrote a thank-you email yesterday evening.", "他昨晚写了一封感谢邮件。", "yesterday"),
        "pp": ("She has written three articles this month.", "她这个月已经写了三篇文章。", "has"),
    },
}

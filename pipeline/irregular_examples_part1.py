"""
Curated natural everyday bilingual examples for Irregular Verbs (Part 1: 1–105, arise–overthrow).
Format: word -> { tense_key: (en_sentence, zh_sentence, cue_phrase) }
"""

EXAMPLES_PART1: dict[str, dict[str, tuple[str, str, str]]] = {
    "arise": {
        "base": ("New questions often arise during team discussions.", "团队讨论中经常会出现新的问题。", "often"),
        "past": ("An unexpected problem arose right before the launch.", "发布前夕突然出现了一个意想不到的问题。", "before"),
        "pp": ("Several technical issues have arisen since the update.", "自更新以来，已经出现了好几个技术问题。", "have"),
    },
    "awake": {
        "base": ("Birds usually awake early in the spring morning.", "春天清晨，鸟儿通常会很早醒来。", "usually"),
        "past": ("She awoke to the sound of heavy rain outside.", "她被窗外的大雨声吵醒了。", "to"),
        "pp": ("He has awoken with a much clearer mind today.", "他今天醒来后头脑清醒多了。", "has"),
    },
    "babysit": {
        "base": ("I sometimes babysit my neighbor's kids on Fridays.", "我周五有时会帮邻居照看孩子。", "sometimes"),
        "past": ("She babysat her little cousin all evening yesterday.", "她昨晚照看了她的小表弟一整个晚上。", "yesterday"),
        "pp": ("He has babysat for that family several times before.", "他之前帮那家人照看过好几次孩子。", "has"),
    },
    "be": {
        "base": ("Try to be patient when learning a new skill.", "学习新技能时尽量保持耐心。", "to"),
        "past_sg": ("The weather was sunny yesterday afternoon.", "昨天下午天气很晴朗。", "yesterday"),
        "past_pl": ("They were very happy to hear the good news yesterday.", "他们昨天听到这个好消息非常开心。", "yesterday"),
        "pp": ("She has been a teacher for ten years.", "她当老师已经十年了。", "has"),
    },
    "bear": {
        "base": ("This wooden bridge can bear heavy trucks safely.", "这座木桥可以安全承受重型卡车的重量。", "can"),
        "past": ("He bore the heavy workload without complaining once.", "他承担了繁重的工作量，一句怨言也没有。", "without"),
        "pp": ("The heavy repair costs have been borne by the insurance company.", "高额维修费用已由保险公司承担。", "have been"),
    },
    "beat": {
        "base": ("We always beat the traffic by leaving at seven.", "我们总是七点出发来避开早高峰堵车。", "always"),
        "past": ("Our school team beat the defending champions last night.", "我们校队昨晚击败了卫冕冠军。", "last night"),
        "pp": ("She has beaten her personal record twice this year.", "她今年已经两次打破了个人纪录。", "has"),
    },
    "become": {
        "base": ("Days become much shorter in late autumn.", "深秋时节白昼会变得短得多。", "in late autumn"),
        "past": ("After years of practice, he became a skilled pianist.", "经过多年练习，他成了一名技艺娴熟的钢琴家。", "After"),
        "pp": ("Remote work has become very common in recent years.", "近年来远程办公已经变得非常普遍。", "has"),
    },
    "begin": {
        "base": ("Classes usually begin at eight in the morning.", "课程通常在早上八点开始。", "usually"),
        "past": ("It began to rain just as we left the building.", "我们刚走出大楼，天就开始下雨了。", "just as"),
        "pp": ("The concert has already begun, so please walk quietly.", "音乐会已经开始了，请轻声入场。", "has already"),
    },
    "bend": {
        "base": ("Please bend your knees when lifting heavy boxes.", "搬重箱子时请弯曲膝盖。", "when"),
        "past": ("She bent down to pick up the dropped keys.", "她弯腰捡起了掉在地上的钥匙。", "down"),
        "pp": ("The strong wind has bent several young trees along the road.", "大风把路边好几棵小树都吹弯了。", "has"),
    },
    "bet": {
        "base": ("I bet you will love this new coffee shop.", "我敢打赌你一定会喜欢这家新开的咖啡馆。", "will"),
        "past": ("He bet twenty dollars on the underdog last weekend.", "他上周末押了二十美元在冷门队身上。", "last weekend"),
        "pp": ("They have bet a lot of money on this startup.", "他们在这家初创公司身上押注了不少资金。", "have"),
    },
    "bid": {
        "base": ("Many collectors bid online for rare vintage watches.", "许多收藏家会在网上竞拍稀有的复古腕表。", "online"),
        "past": ("She bid two hundred dollars for the antique lamp yesterday.", "她昨天为那盏古董台灯出价两百美元。", "yesterday"),
        "pp": ("Several construction firms have bid for the new bridge project.", "好几家建筑公司已经为新大桥项目投了标。", "have"),
    },
    "bind": {
        "base": ("Shared goals bind the whole team together closely.", "共同的目标把整个团队紧密凝聚在一起。", "together"),
        "past": ("The nurse gently bound his injured ankle with a bandage.", "护士用绷带轻轻包扎了他受伤的脚踝。", "with"),
        "pp": ("These handmade notebooks are bound in soft brown leather.", "这些手工笔记本是用柔软的棕色皮革装订的。", "are"),
    },
    "bite": {
        "base": ("Be careful, because stray dogs sometimes bite strangers.", "小心点，因为流浪狗有时会咬陌生人。", "sometimes"),
        "past": ("A mosquito bit my arm while I was camping last night.", "昨晚露营时一只蚊子咬了我的手臂。", "last night"),
        "pp": ("Have you ever been bitten by a bee in summer?", "你夏天被蜜蜂蜇过吗？", "Have"),
    },
    "bleed": {
        "base": ("Small paper cuts rarely bleed for very long.", "小小的纸划伤很少会流很长时间的血。", "rarely"),
        "past": ("His knee bled a little after he fell off the bike.", "他从自行车上摔下来后，膝盖流了点血。", "after"),
        "pp": ("The wound has stopped now, though it had bled heavily.", "伤口现在已经止血了，虽然刚才流了不少血。", "had"),
    },
    "blow": {
        "base": ("Cool breezes often blow across the lake in summer.", "夏天湖面上经常吹来凉爽的微风。", "often"),
        "past": ("The fierce wind blew my hat off yesterday morning.", "昨天早上的大风把我的帽子吹掉了。", "yesterday"),
        "pp": ("The storm has blown down several branches in the park.", "暴风雨把公园里的好几根树枝都吹断了。", "has"),
    },
    "break": {
        "base": ("Thin glass bowls break easily if you drop them.", "薄玻璃碗如果不小心摔了很容易碎。", "easily"),
        "past": ("He accidentally broke his favorite mug yesterday morning.", "他昨天早上不小心打碎了他最喜欢的马克杯。", "yesterday"),
        "pp": ("Someone has broken the lock on the garden gate.", "有人弄坏了花园大门上的锁。", "has"),
    },
    "breed": {
        "base": ("Some farmers breed sheep for high-quality wool.", "一些农场主饲养绵羊以获取优质羊毛。", "for"),
        "past": ("His grandfather bred racing horses on a small ranch.", "他的祖父曾在一个小牧场里饲养赛马。", "on"),
        "pp": ("These guide dogs have been bred specifically to help people.", "这些导盲犬是专门培育来帮助人类的。", "have been"),
    },
    "bring": {
        "base": ("Please bring an umbrella in case it rains later.", "请带上一把雨伞，以防待会儿下雨。", "Please"),
        "past": ("She brought homemade cookies to the office this morning.", "她今天早上带了自制曲奇来办公室。", "this morning"),
        "pp": ("They have brought everything we need for the picnic.", "他们已经把野餐需要的所有东西都带来了。", "have"),
    },
    "broadcast": {
        "base": ("They broadcast the evening news live at seven.", "他们每天七点准时直播晚间新闻。", "at seven"),
        "past": ("The station broadcast the championship match live last night.", "电视台昨晚现场直播了这场冠军赛。", "last night"),
        "pp": ("The president's speech has been broadcast across the country.", "总统的演讲已经在全国范围内播出。", "has been"),
    },
    "build": {
        "base": ("Local workers build wooden cabins in the mountains.", "当地工人在山里建造木屋。", "in the mountains"),
        "past": ("The city built a new subway line two years ago.", "这座城市两年前修建了一条新地铁线。", "two years ago"),
        "pp": ("That historic library was built more than a century ago.", "那座历史悠久的图书馆建于一个多世纪以前。", "was"),
    },
    "burn": {
        "base": ("Dry leaves burn very quickly in autumn.", "干燥的树叶在秋天烧得很快。", "in autumn"),
        "past": ("He accidentally burned the toast this morning.", "他今天早上不小心把吐司烤焦了。", "this morning"),
        "pp": ("The campfire has burned down to glowing embers.", "篝火已经燃成了通红的余烬。", "has"),
    },
    "burst": {
        "base": ("Overfilled balloons burst with a loud pop.", "充气过满的气球会砰的一声炸开。", "with"),
        "past": ("Everyone burst out laughing when he told the joke.", "他讲完那个笑话后，大家都哈哈大笑起来。", "when"),
        "pp": ("The freezing weather has burst a water pipe in the basement.", "严寒天气把地下室的一根水管冻裂了。", "has"),
    },
    "buy": {
        "base": ("I usually buy fresh vegetables at the local market.", "我通常在当地菜市场买新鲜蔬菜。", "usually"),
        "past": ("She bought a new pair of running shoes yesterday.", "她昨天买了一双新跑鞋。", "yesterday"),
        "pp": ("We have already bought our train tickets for the holiday.", "我们已经买好了假期的火车票。", "have already"),
    },
    "can": {
        "base": ("She can speak three languages very fluently.", "她能非常流利地说三种语言。", "very fluently"),
        "past": ("When I was five, I could already ride a bicycle.", "我五岁的时候就已经会骑自行车了。", "When I was five"),
    },
    "cast": {
        "base": ("Tall pine trees cast cool shadows across the path.", "高大的松树在小路上投下清凉的树影。", "across"),
        "past": ("Millions of citizens cast their votes in yesterday's election.", "数百万公民在昨天的选举中投了票。", "yesterday's"),
        "pp": ("The director has cast a talented newcomer in the lead role.", "导演已经选定了一位很有天赋的新人担任主角。", "has"),
    },
    "catch": {
        "base": ("I always catch the eight o'clock train to work.", "我每天都赶八点的火车去上班。", "always"),
        "past": ("She caught a slight cold after walking in the rain.", "她淋雨走路后稍微着了点凉。", "after"),
        "pp": ("The police have caught the thief who stole the bike.", "警方已经抓住了偷自行车的小偷。", "have"),
    },
    "choose": {
        "base": ("You can choose any seat you like in this room.", "你可以选这间屋里任何你喜欢的座位。", "can"),
        "past": ("They chose a quiet seaside hotel for their vacation.", "他们为假期选了一家安静的海边酒店。", "for"),
        "pp": ("She has been chosen to represent our school at the contest.", "她已被选派代表我们学校参加比赛。", "has been"),
    },
    "cling": {
        "base": ("Wet clothes cling uncomfortably to your skin.", "湿衣服贴在皮肤上很不舒服。", "to"),
        "past": ("The frightened child clung tightly to his mother's hand.", "受惊的孩子紧紧抓着妈妈的手。", "tightly"),
        "pp": ("Thick fog has clung to the valley all morning.", "浓雾整个上午都笼罩在山谷里不散。", "has"),
    },
    "clothe": {
        "base": ("Parents work hard to feed and clothe their children.", "父母辛勤工作，为孩子们提供衣食。", "to"),
        "past": ("The volunteers clothed dozens of families after the flood.", "洪水过后，志愿者们为几十户家庭提供了衣物。", "after"),
        "pp": ("The mountain peaks are clothed in white snow all winter.", "整个冬天，山峰都被皑皑白雪覆盖。", "are"),
    },
    "come": {
        "base": ("Please come to my office whenever you have a question.", "你随时有问题都可以来我办公室。", "whenever"),
        "past": ("My old friend came to visit me last weekend.", "我的老朋友上周末来看望了我。", "last weekend"),
        "pp": ("Spring has finally come after a long cold winter.", "漫长寒冷的冬天过后，春天终于来了。", "has finally"),
    },
    "cost": {
        "base": ("Good running shoes usually cost around a hundred dollars.", "一双好跑鞋通常要一百美元左右。", "usually"),
        "past": ("The car repair cost much more than we expected yesterday.", "昨天的修车费用比我们预想的贵得多。", "yesterday"),
        "pp": ("That careless mistake has cost the company a lot of time.", "那个粗心的错误让公司耗费了大量时间。", "has"),
    },
    "creep": {
        "base": ("Cats creep silently toward birds in the garden.", "猫会在花园里悄无声息地朝小鸟靠近。", "silently"),
        "past": ("He crept quietly downstairs so he wouldn't wake anyone.", "他悄悄溜下楼，免得吵醒别人。", "quietly"),
        "pp": ("A few small typos have crept into the final report.", "最终报告里还是混进了几个小拼写错误。", "have"),
    },
    "cut": {
        "base": ("Please cut the bread into thin slices.", "请把面包切成薄片。", "Please"),
        "past": ("He accidentally cut his finger while cooking yesterday.", "他昨天做饭时不小心切到了手指。", "yesterday"),
        "pp": ("They have cut production costs by twenty percent.", "他们已经将生产成本降低了百分之二十。", "have"),
    },
    "deal": {
        "base": ("Customer support teams deal with dozens of calls every day.", "客服团队每天要处理几十通电话。", "every day"),
        "past": ("She dealt with the complaint calmly and politely yesterday.", "她昨天冷静而礼貌地处理了那起投诉。", "yesterday"),
        "pp": ("We have already dealt with all the urgent emails today.", "我们今天已经处理完所有紧急邮件了。", "have already"),
    },
    "dig": {
        "base": ("Dogs love to dig small holes in soft backyard soil.", "狗喜欢在后院松软的泥土里挖小洞。", "to"),
        "past": ("The gardeners dug a deep hole to plant the oak tree.", "园丁们挖了一个深坑来种那棵橡树。", "to plant"),
        "pp": ("Workers have dug a new tunnel right beneath the river.", "工人们已经在河底正下方挖通了一条新隧道。", "have"),
    },
    "dive": {
        "base": ("Tourists love to dive around the coral reefs here.", "游客们喜欢在这片珊瑚礁附近潜水。", "to"),
        "past": ("He dove straight into the cool swimming pool yesterday.", "他昨天直接扎进了清凉的游泳池。", "yesterday"),
        "pp": ("She has dived in over twenty countries around the world.", "她已经在全世界二十多个国家潜过水了。", "has"),
    },
    "do": {
        "base": ("I always do my homework before dinner.", "我总是在晚饭前完成作业。", "always"),
        "past": ("She did a great job on the presentation yesterday.", "她昨天的演讲做得很出色。", "yesterday"),
        "pp": ("We have done everything we can to help them.", "我们已经尽一切努力去帮助他们了。", "have"),
    },
    "draw": {
        "base": ("Children love to draw colorful animals with crayons.", "孩子们喜欢用蜡笔画五颜六色的动物。", "to"),
        "past": ("She drew a quick map on a napkin to show the way.", "她在餐巾纸上快速画了张地图来指路。", "on"),
        "pp": ("The new exhibition has drawn thousands of visitors this week.", "这个新展览本周已经吸引了数千名观众。", "has"),
    },
    "dream": {
        "base": ("Many young athletes dream of competing in the Olympics.", "许多年轻运动员梦想参加奥运会。", "of"),
        "past": ("I dreamed about flying over the ocean last night.", "我昨晚梦见自己在海洋上空飞翔。", "last night"),
        "pp": ("She has dreamed of opening her own bakery for years.", "她多年来一直梦想开一家自己的烘焙店。", "has"),
    },
    "drink": {
        "base": ("I drink a glass of warm water every morning.", "我每天早上喝一杯温水。", "every morning"),
        "past": ("We drank hot chocolate by the fireplace last night.", "昨晚我们在壁炉旁喝了热巧克力。", "last night"),
        "pp": ("He has already drunk three cups of coffee today.", "他今天已经喝了三杯咖啡了。", "has already"),
    },
    "drive": {
        "base": ("My parents drive to the countryside on weekends.", "我父母周末会开车去乡下。", "on weekends"),
        "past": ("We drove along the coast highway last summer.", "去年夏天我们沿着海岸公路自驾。", "last summer"),
        "pp": ("She has driven this car for more than five years.", "这辆车她已经开了五年多了。", "has"),
    },
    "dwell": {
        "base": ("Try not to dwell on past mistakes for too long.", "尽量不要在过去的错误上纠结太久。", "not to"),
        "past": ("The poet dwelt in a quiet mountain village for ten years.", "这位诗人曾在一座安静的山村居住了十年。", "for ten years"),
        "pp": ("Many ancient tribes had dwelt along this fertile river valley.", "许多古代部落曾聚居在这片肥沃的河谷沿岸。", "had"),
    },
    "eat": {
        "base": ("We usually eat dinner together at seven.", "我们通常七点一起吃晚饭。", "usually"),
        "past": ("They ate fresh sushi at a cozy restaurant last night.", "他们昨晚在一家温馨的餐厅吃了新鲜寿司。", "last night"),
        "pp": ("Have you eaten breakfast yet this morning?", "你今天早上吃早饭了吗？", "Have"),
    },
    "fall": {
        "base": ("Golden leaves fall gently from the trees in October.", "十月里金黄的树叶从树上轻轻飘落。", "in October"),
        "past": ("He slipped on the wet floor and fell yesterday.", "他昨天在湿滑的地板上滑倒了。", "yesterday"),
        "pp": ("Temperatures have fallen sharply since last weekend.", "自上周末以来，气温急剧下降。", "have"),
    },
    "feed": {
        "base": ("Please feed the cat before you leave for work.", "出门上班前请给猫喂食。", "Please"),
        "past": ("She fed the hungry ducks by the pond yesterday.", "她昨天在池塘边喂了饥饿的鸭子。", "yesterday"),
        "pp": ("Have you fed the dog yet this evening?", "今晚你喂过狗了吗？", "Have"),
    },
    "feel": {
        "base": ("I always feel refreshed after a short morning walk.", "早晨散一会儿步后，我总是觉得神清气爽。", "always"),
        "past": ("She felt much better after getting some rest yesterday.", "她昨天休息了一会儿后感觉好多了。", "yesterday"),
        "pp": ("I have never felt so relaxed on a holiday before.", "我以前度假从未觉得如此放松过。", "have never"),
    },
    "fight": {
        "base": ("Firefighters bravely fight wildfires every dry season.", "消防员每个旱季都在英勇扑救山火。", "every"),
        "past": ("The two boxers fought for twelve intense rounds last night.", "两位拳击手昨晚激战了十二个回合。", "last night"),
        "pp": ("Doctors have fought tirelessly against the disease for months.", "医生们数月来一直在不知疲倦地与这种疾病作斗争。", "have"),
    },
    "find": {
        "base": ("I can never find my glasses when I need them.", "我需要眼镜的时候总是找不到。", "never"),
        "past": ("She found a lost wallet on the park bench yesterday.", "她昨天在公园长椅上捡到了一个丢失的钱包。", "yesterday"),
        "pp": ("Scientists have found a new way to recycle plastic.", "科学家们找到了一种回收塑料的新方法。", "have"),
    },
    "flee": {
        "base": ("Wild deer quickly flee whenever they hear footsteps.", "野鹿一听到脚步声就会迅速逃走。", "whenever"),
        "past": ("Local residents fled to higher ground before the storm arrived.", "暴风雨来临前，当地居民撤离到了地势更高的地方。", "before"),
        "pp": ("Thousands of birds have fled south for the winter.", "成千上万只鸟已经飞往南方过冬。", "have"),
    },
    "fling": {
        "base": ("Excited kids often fling their backpacks onto the sofa.", "兴奋的孩子们经常把书包随手甩到沙发上。", "often"),
        "past": ("She flung open the curtains to let in the morning sun.", "她一把拉开窗帘，让清晨的阳光照进来。", "open"),
        "pp": ("The strong wave had flung seashells all across the beach.", "巨浪把贝壳抛撒得满海滩都是。", "had"),
    },
    "fly": {
        "base": ("Direct flights fly from Shanghai to Tokyo in three hours.", "直飞航班从上海飞往东京只需三小时。", "in three hours"),
        "past": ("We flew to London for a conference last month.", "我们上个月飞去伦敦参加了一场会议。", "last month"),
        "pp": ("He has flown across the Pacific Ocean dozens of times.", "他已经飞越太平洋几十次了。", "has"),
    },
    "forbid": {
        "base": ("School rules forbid students from using phones in class.", "校规禁止学生在课堂上使用手机。", "from"),
        "past": ("The doctor forbade him to eat spicy food for a month.", "医生禁止他一个月内吃辛辣食物。", "for a month"),
        "pp": ("Photography is strictly forbidden inside the art museum.", "美术馆内严禁拍照。", "is"),
    },
    "forecast": {
        "base": ("Weather apps forecast rain and wind for the weekend.", "天气应用预报本周末会有风雨。", "for the weekend"),
        "past": ("Economists forecast steady growth for the market last year.", "经济学家去年预测市场将稳步增长。", "last year"),
        "pp": ("Heavy snow has been forecast for the northern region tonight.", "气象台预报今晚北方地区将有大雪。", "has been"),
    },
    "foresee": {
        "base": ("Nobody can foresee every twist in the future.", "没有人能预见未来的每一次转折。", "can"),
        "past": ("Few analysts foresaw how quickly the trend would spread.", "很少有分析师预见到这股趋势会蔓延得如此之快。", "how"),
        "pp": ("Such a sudden drop in demand could not have been foreseen.", "如此突然的需求下滑是无法预见的。", "have been"),
    },
    "forget": {
        "base": ("Please don't forget to lock the front door tonight.", "今晚请别忘了锁前门。", "Please"),
        "past": ("I forgot my umbrella on the subway this morning.", "我今天早上把雨伞忘在地铁上了。", "this morning"),
        "pp": ("She has completely forgotten his phone number.", "她已经完全忘记他的电话号码了。", "has"),
    },
    "forgive": {
        "base": ("True friends learn to forgive small mistakes easily.", "真正的朋友会学着宽容彼此的小错误。", "to"),
        "past": ("She forgave him as soon as he apologized sincerely.", "他一真诚道歉，她就原谅了他。", "as soon as"),
        "pp": ("I have already forgiven you, so let's move forward.", "我已经原谅你了，我们往前看吧。", "have already"),
    },
    "forsake": {
        "base": ("A loyal teammate will never forsake you in hard times.", "忠诚的队友绝不会在困难时刻抛弃你。", "never"),
        "past": ("He forsook his busy city job for a peaceful life on a farm.", "他放弃了繁忙的城市工作，去农场过平静的生活。", "for"),
        "pp": ("That old village has been forsaken by most of its young people.", "那座古老的村庄已经被大多数年轻人离开了。", "has been"),
    },
    "freeze": {
        "base": ("Water begins to freeze when the temperature drops to zero.", "当温度降到零度时，水就开始结冰。", "when"),
        "past": ("The small pond froze solid during the cold snap last week.", "上周寒潮期间，那个小池塘彻底结冰了。", "last week"),
        "pp": ("All the pipes in the cabin have frozen overnight.", "木屋里所有的水管一夜之间都冻住了。", "have"),
    },
    "get": {
        "base": ("I usually get up at seven on weekdays.", "我工作日通常七点起床。", "usually"),
        "past": ("She got an exciting job offer last Friday.", "她上周五收到了一份令人兴奋的录用通知。", "last Friday"),
        "pp": ("He has gotten much better at cooking this year.", "他今年做饭手艺进步了很多。", "has"),
    },
    "give": {
        "base": ("They often give helpful advice to new employees.", "他们经常给新员工提很有帮助的建议。", "often"),
        "past": ("He gave me a wonderful book for my birthday.", "我生日那天他送了我一本很棒的书。", "for my birthday"),
        "pp": ("She has given three lectures at the university this term.", "她这学期已经在大学做了三场讲座。", "has"),
    },
    "go": {
        "base": ("We go for a walk in the park every evening.", "我们每天傍晚都会去公园散步。", "every evening"),
        "past": ("They went to the beach together last Sunday.", "他们上周日一起去了海滩。", "last Sunday"),
        "pp": ("My colleague has gone to Beijing on a business trip.", "我的同事去北京出差了。", "has"),
    },
    "grind": {
        "base": ("I like to grind fresh coffee beans every morning.", "我喜欢每天早上现磨新鲜咖啡豆。", "every morning"),
        "past": ("The chef ground black pepper directly over the pasta.", "厨师直接把黑胡椒磨碎撒在意面上。", "over"),
        "pp": ("These spices have been finely ground for the curry sauce.", "这些香料已经磨成细粉用来做咖喱酱了。", "have been"),
    },
    "grow": {
        "base": ("Fresh herbs grow very fast on a sunny balcony.", "新鲜香草在阳光充足的阳台上长得很快。", "very fast"),
        "past": ("My nephew grew five centimeters taller over the summer.", "我侄子整个夏天长高了五厘米。", "over the summer"),
        "pp": ("The small startup has grown into a global company.", "这家小初创公司已经成长为一家跨国企业。", "has"),
    },
    "hang": {
        "base": ("Please hang your wet coat on the rack by the door.", "请把你的湿外套挂在门边的衣架上。", "Please"),
        "past": ("She hung a framed landscape painting above the sofa yesterday.", "她昨天在沙发上方挂了一幅装裱好的风景画。", "yesterday"),
        "pp": ("Colorful lanterns have been hung along the whole street.", "整条街都已经挂满了五颜六色的灯笼。", "have been"),
    },
    "have": {
        "base": ("We have a team meeting every Monday morning.", "我们每周一上午都有团队例会。", "every Monday"),
        "past": ("They had a delicious picnic by the lake yesterday.", "他们昨天在湖边享用了一顿美味的野餐。", "yesterday"),
        "pp": ("I have had this backpack since my college days.", "我从大学时代起就一直用这个背包。", "have"),
    },
    "hear": {
        "base": ("Can you hear the birds singing outside the window?", "你能听见窗外小鸟在唱歌吗？", "Can"),
        "past": ("I heard a great new song on the radio yesterday.", "我昨天在广播里听到一首很棒的新歌。", "yesterday"),
        "pp": ("Have you heard the latest news about the project?", "你听说关于这个项目的最新消息了吗？", "Have"),
    },
    "hide": {
        "base": ("Squirrels hide acorns underground before winter arrives.", "松鼠在冬天到来前会把橡果藏在地下。", "before"),
        "past": ("The kids hid behind the big oak tree during the game.", "玩游戏时孩子们躲在了大橡树后面。", "during"),
        "pp": ("She has hidden the birthday present inside the closet.", "她把生日礼物藏进了衣柜里。", "has"),
    },
    "hit": {
        "base": ("Strong waves often hit the rocky cliffs during storms.", "暴风雨期间巨浪经常拍打岩石峭壁。", "often"),
        "past": ("The baseball player hit a home run last night.", "那位棒球选手昨晚打出了一个本垒打。", "last night"),
        "pp": ("Our region has been hit by three typhoons this summer.", "我们地区今年夏天已经遭受了三次台风袭击。", "has been"),
    },
    "hold": {
        "base": ("Please hold the handrail when walking down the stairs.", "下楼梯时请扶好扶手。", "Please"),
        "past": ("She held the door open for the elderly man yesterday.", "她昨天为那位老人拉住了门。", "yesterday"),
        "pp": ("The annual book fair has been held here for ten years.", "一年一度的书展已经在这里举办了十年。", "has been"),
    },
    "hurt": {
        "base": ("Tight shoes always hurt my feet after a long walk.", "走远路时紧鞋子总是磨得我脚疼。", "always"),
        "past": ("He hurt his ankle while playing basketball yesterday.", "他昨天打篮球时扭伤了脚踝。", "yesterday"),
        "pp": ("Thankfully, nobody was hurt in the minor traffic accident.", "幸好在那起轻微交通事故中没有人受伤。", "was"),
    },
    "input": {
        "base": ("Please input your password carefully to sign in.", "请仔细输入你的密码以登录。", "Please"),
        "past": ("She input all the survey numbers into the sheet yesterday.", "她昨天把所有调研数据都录入了表格。", "yesterday"),
        "pp": ("The clerk has already input every order into the system.", "店员已经把每一笔订单都录入系统了。", "has already"),
    },
    "keep": {
        "base": ("I always keep a small notebook in my pocket.", "我兜里总是揣着一个小笔记本。", "always"),
        "past": ("He kept his promise and arrived right on time.", "他信守承诺，准时到达了。", "on time"),
        "pp": ("She has kept all the letters from her childhood friends.", "她一直珍藏着儿时朋友们写来的所有信件。", "has"),
    },
    "kneel": {
        "base": ("Gardeners often kneel on a soft pad to plant flowers.", "园丁们种花时经常跪在软垫上。", "often"),
        "past": ("He knelt down to tie his little daughter's shoelaces.", "他蹲跪下来帮小女儿系鞋带。", "down"),
        "pp": ("She has knelt beside the flower bed for almost an hour.", "她已经在花坛边跪着整理了快一个小时了。", "has"),
    },
    "knit": {
        "base": ("My grandmother loves to knit warm scarves in winter.", "我奶奶冬天喜欢织暖和的围巾。", "in winter"),
        "past": ("She knitted a cozy blue sweater for her grandson last month.", "她上个月给孙子织了一件舒适的蓝色毛衣。", "last month"),
        "pp": ("This wool blanket was hand-knitted by my aunt.", "这条羊毛毯是我阿姨亲手编织的。", "was"),
    },
    "know": {
        "base": ("Do you know the fastest way to the train station?", "你知道去火车站最快的路怎么走吗？", "Do"),
        "past": ("She knew the answer immediately when the teacher asked.", "老师一提问，她立刻就知道答案了。", "when"),
        "pp": ("We have known each other since primary school.", "我们从小学起就认识彼此了。", "have"),
    },
    "lay": {
        "base": ("Please lay the clean plates gently on the dining table.", "请把干净的盘子轻轻摆在餐桌上。", "Please"),
        "past": ("He laid his heavy backpack on the bench to rest.", "他把沉重的背包放在长椅上休息了一下。", "on"),
        "pp": ("The builders have already laid the bricks for the wall.", "建筑工人们已经把砌墙的砖铺好了。", "have already"),
    },
    "lead": {
        "base": ("Good habits lead to lasting success over time.", "好习惯假以时日会带来持久的成功。", "over time"),
        "past": ("The experienced guide led our group safely up the trail.", "经验丰富的向导带领我们一行安全走上了山路。", "safely"),
        "pp": ("Her hard work has led to a well-deserved promotion.", "她的努力工作为她赢得了当之无愧的晋升。", "has"),
    },
    "lean": {
        "base": ("Please don't lean against the freshly painted wall.", "请不要靠在刚刷过漆的墙上。", "Please"),
        "past": ("He leaned forward to hear her whisper more clearly.", "他向前倾身，好更清楚地听清她的低语。", "forward"),
        "pp": ("Someone has leaned an old bicycle against our garden fence.", "有人把一辆旧自行车靠在了我们花园的栅栏上。", "has"),
    },
    "leap": {
        "base": ("Dolphins often leap joyfully out of the ocean waves.", "海豚经常欢快地跃出海浪。", "often"),
        "past": ("The cat leaped effortlessly onto the high windowsill yesterday.", "那只猫昨天轻而易举地跳上了高高的窗台。", "yesterday"),
        "pp": ("Sales of electric cars have leaped dramatically this year.", "今年电动汽车的销量大幅跃升。", "have"),
    },
    "learn": {
        "base": ("Children learn new languages remarkably quickly.", "孩子们学习新语言的速度快得惊人。", "quickly"),
        "past": ("I learned how to bake sourdough bread last weekend.", "我上周末学会了怎么烤酸面包。", "last weekend"),
        "pp": ("She has learned a great deal from this internship.", "她从这次实习中学到了很多东西。", "has"),
    },
    "leave": {
        "base": ("What time do you usually leave home for work?", "你平时几点出门去上班？", "usually"),
        "past": ("The train left the platform right on schedule yesterday.", "火车昨天准点驶离了站台。", "yesterday"),
        "pp": ("Someone has left a blue umbrella in the meeting room.", "有人把一把蓝色雨伞落在了会议室里。", "has"),
    },
    "lend": {
        "base": ("Could you lend me a pen for just a minute?", "你能借我一支笔用一分钟吗？", "Could"),
        "past": ("My neighbor kindly lent me his ladder yesterday afternoon.", "昨天下午我的邻居好心借给了我他的梯子。", "yesterday"),
        "pp": ("The library has lent out over five hundred books today.", "图书馆今天已经借出了五百多本书。", "has"),
    },
    "let": {
        "base": ("Please let me know as soon as you arrive home.", "你一到家请马上告诉我。", "Please"),
        "past": ("My parents let me stay up late on New Year's Eve.", "除夕夜父母允许我熬夜守岁。", "on New Year's Eve"),
        "pp": ("The coach has let the younger players join the final match.", "教练已经让年轻球员上场参加决赛了。", "has"),
    },
    "lie": {
        "base": ("I like to lie on the grass and watch the clouds.", "我喜欢躺在草地上看云朵。", "to"),
        "past": ("He lay down on the sofa for a short nap yesterday.", "他昨天在沙发上躺下来小睡了一会儿。", "yesterday"),
        "pp": ("The old wooden boat has lain untouched on the shore for years.", "那艘旧木船在岸边无人问津地搁置了好多年。", "has"),
    },
    "light": {
        "base": ("We always light candles when the power goes out.", "停电时我们总是点起蜡烛。", "always"),
        "past": ("She lit a cozy fire in the fireplace last night.", "昨晚她在壁炉里生起了温暖的炉火。", "last night"),
        "pp": ("The whole square has been lit up for the festival.", "整个广场都已经为节日点亮了灯光。", "has been"),
    },
    "lose": {
        "base": ("Don't lose your patience when traffic moves slowly.", "堵车走得慢时别失去耐心。", "when"),
        "past": ("He lost his house keys on the way home yesterday.", "他昨天在回家的路上弄丢了家门钥匙。", "yesterday"),
        "pp": ("I have lost track of how many books I read this year.", "我已经记不清今年读了多少本书了。", "have"),
    },
    "make": {
        "base": ("I like to make fresh orange juice on Sunday mornings.", "我喜欢在周日早上鲜榨橙汁。", "on Sunday"),
        "past": ("She made a delicious vegetable soup for dinner last night.", "她昨晚做了一锅美味的蔬菜汤当晚餐。", "last night"),
        "pp": ("We have made steady progress on the new design this week.", "我们本周在新设计上取得了稳步进展。", "have"),
    },
    "may": {
        "base": ("You may borrow my dictionary whenever you need it.", "你随时需要都可以借用我的词典。", "whenever"),
        "past": ("She said she might join us for dinner later.", "她说她晚点可能会和我们一起吃晚饭。", "said"),
    },
    "mean": {
        "base": ("What does this Japanese word mean in English?", "这个日语单词用英语是什么意思？", "does"),
        "past": ("I meant to call you yesterday, but my phone died.", "我昨天本来打算给你打电话的，但手机没电了。", "yesterday"),
        "pp": ("Your kind support has meant a great deal to our family.", "你善意的支持对我们一家意义重大。", "has"),
    },
    "meet": {
        "base": ("Let's meet at the coffee shop near the station.", "我们在车站附近的咖啡馆碰面吧。", "Let's"),
        "past": ("I met an old college classmate on the subway yesterday.", "我昨天在地铁上偶遇了一位大学老同学。", "yesterday"),
        "pp": ("Have you ever met anyone from Iceland before?", "你以前见过冰岛人吗？", "Have"),
    },
    "mislead": {
        "base": ("Exaggerated headlines often mislead busy readers.", "夸张的标题经常误导匆忙的读者。", "often"),
        "past": ("The outdated map misled us onto a narrow dirt road.", "那张过时的地图把我们误导到了一条狭窄的土路上。", "onto"),
        "pp": ("Many shoppers have been misled by unclear discount labels.", "许多顾客被含糊的折扣标签误导了。", "have been"),
    },
    "mistake": {
        "base": ("People often mistake the twins for each other at school.", "在学校里大家经常把这对双胞胎认错。", "often"),
        "past": ("I mistook his suitcase for mine at the airport yesterday.", "我昨天在机场把他的行李箱错当成我的了。", "yesterday"),
        "pp": ("She has often been mistaken for a professional violinist.", "她经常被人误以为是职业小提琴手。", "has often been"),
    },
    "misunderstand": {
        "base": ("It is easy to misunderstand tone in short text messages.", "简短的文字消息很容易让人误解语气。", "to"),
        "past": ("He misunderstood the directions and turned left instead of right.", "他听错了路线，本该右转却向左转了。", "and"),
        "pp": ("My remark has been completely misunderstood by the audience.", "我的话被听众完全误解了。", "has been"),
    },
    "mow": {
        "base": ("My dad likes to mow the front lawn every Saturday.", "我爸爸喜欢每周六修剪前院的草坪。", "every Saturday"),
        "past": ("He mowed the whole backyard before the rain started.", "在下雨前他把整个后院的草都割完了。", "before"),
        "pp": ("The park grass has just been freshly mown this morning.", "公园的草坪今天早上刚刚修剪过。", "has just been"),
    },
    "must": {
        "base": ("You must wear a seatbelt whenever you ride in a car.", "无论何时乘车你都必须系好安全带。", "whenever"),
        "past": ("He realized he must finish the draft before midnight.", "他意识到自己必须在午夜前完成初稿。", "realized"),
    },
    "offset": {
        "base": ("Solar panels help offset our monthly electricity bills.", "太阳能电池板有助于抵消我们每月的电费。", "help"),
        "past": ("Strong online sales offset the drop in store visits last month.", "上个月强劲的线上销量抵消了门店客流的下滑。", "last month"),
        "pp": ("The extra shipping cost has been offset by a bulk discount.", "额外的运费已经被批量折扣抵消了。", "has been"),
    },
    "outgrow": {
        "base": ("Toddlers outgrow their shoes every few months.", "幼儿每隔几个月鞋子就会穿小。", "every"),
        "past": ("He quickly outgrew his first bicycle before turning eight.", "他还没满八岁，第一辆自行车就骑小了。", "before"),
        "pp": ("Our growing team has outgrown this small office space.", "不断壮大的团队已经觉得这间小办公室不够用了。", "has"),
    },
    "output": {
        "base": ("This compact printer can output thirty pages per minute.", "这台紧凑型打印机每分钟能输出三十页。", "can"),
        "past": ("The script output a clean summary table yesterday.", "这个脚本昨天输出了一份整洁的汇总表。", "yesterday"),
        "pp": ("The solar farm has output record clean energy this summer.", "这座太阳能电站今年夏天输出了创纪录的清洁能源。", "has"),
    },
    "overcome": {
        "base": ("Daily practice helps you overcome stage fright gradually.", "每天练习能帮你逐渐克服怯场。", "gradually"),
        "past": ("She overcame a serious knee injury to finish the marathon.", "她克服了严重的膝伤，完成了马拉松比赛。", "to finish"),
        "pp": ("The team has overcome every major hurdle on schedule.", "团队已经按计划克服了所有主要障碍。", "has"),
    },
    "overdo": {
        "base": ("Try not to overdo your workout on the very first day.", "第一天锻炼时尽量不要用力过猛。", "not to"),
        "past": ("He overdid the salt in the soup last night.", "昨晚他在汤里放盐放多了。", "last night"),
        "pp": ("I think we have slightly overdone the holiday decorations.", "我觉得我们的节日装饰稍微有点过头了。", "have"),
    },
    "overhear": {
        "base": ("In crowded cafes, you sometimes overhear funny stories.", "在拥挤的咖啡馆里，你有时会无意中听到有趣的故事。", "sometimes"),
        "past": ("I overheard them planning a surprise party for Leo yesterday.", "我昨天无意中听到他们在给里奥策划惊喜派对。", "yesterday"),
        "pp": ("She realized her private phone call had been overheard.", "她意识到自己刚才的私人电话被人无意听到了。", "had been"),
    },
    "override": {
        "base": ("Pilots can override the autopilot whenever necessary.", "必要时飞行员可以手动接管自动驾驶系统。", "can"),
        "past": ("The committee overrode the initial budget proposal yesterday.", "委员会昨天否决了最初的预算方案。", "yesterday"),
        "pp": ("The default setting has been overridden by your custom profile.", "默认设置已被你的自定义配置覆盖。", "has been"),
    },
    "oversee": {
        "base": ("Experienced managers oversee daily operations at the factory.", "经验丰富的经理负责监督工厂的日常运营。", "daily"),
        "past": ("She oversaw the entire office move last month smoothly.", "她上个月顺利统筹了整个办公室的搬迁工作。", "last month"),
        "pp": ("He has overseen more than twenty construction projects so far.", "到目前为止，他已经监管过二十多个建设项目。", "has"),
    },
    "overtake": {
        "base": ("Always check your mirrors before you overtake another car.", "超车前一定要先看后视镜。", "before"),
        "past": ("The Kenyan runner overtook the leader on the final lap.", "那位肯尼亚选手在最后一圈超越了领跑者。", "on the final lap"),
        "pp": ("Mobile payments have overtaken cash in most local shops.", "在大多数当地商店里，移动支付已经超过了现金。", "have"),
    },
    "overthrow": {
        "base": ("Citizens united to overthrow the corrupt regime peacefully.", "公民们团结起来，和平推翻了腐败政权。", "to"),
        "past": ("The rebels overthrew the old dynasty in a single year.", "起义军在一年之内推翻了旧王朝。", "in a single year"),
        "pp": ("Several outdated scientific theories have been overthrown by new evidence.", "好几个过时的科学理论已被新证据推翻。", "have been"),
    },
}

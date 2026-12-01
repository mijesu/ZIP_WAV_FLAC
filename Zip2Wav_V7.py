import os
import sys
import shutil
import subprocess
import re
try:
    import patoolib
except ImportError:
    patoolib = None
import chardet
import unicodedata
from pathlib import Path
from mutagen.wave import WAVE
from mutagen.flac import FLAC, Picture
from mutagen.id3 import ID3, TPE2, TPE1, TALB, TYER, TDRC, TIT2, TRCK, APIC, TCON
from opencc import OpenCC
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request
import urllib.parse
import json

# === System Configuration ===
if sys.stdout.encoding != 'UTF-8':
    sys.stdout.reconfigure(encoding='utf-8')
if sys.stderr.encoding != 'UTF-8':
    sys.stderr.reconfigure(encoding='utf-8')

FFMPEG_PATH = r"D:\Music\Tootkit\ID3_CLI\FFmpeg\ffmpeg.exe"
SUPPORTED_ARCHIVES = ('.zip', '.rar', '.7z', '.tar.gz', '.tar', '.gz')
converter = OpenCC('s2t')

# === Common Chinese Characters for Mojibake Detection & Scoring ===
common_simp = "一乙二十丁厂七卜八人入儿匕几九刁了刀力乃又三干于亏工土士才下寸大丈与万上小口山巾千乞川亿个夕久么勺凡丸及广亡门丫义之尸己已巳弓子卫也女刃飞习叉马乡丰王开井天夫元无云专丐扎艺木五支厅不犬太区历歹友尤匹车巨牙屯戈比互切瓦止少曰日中贝冈内水见午牛手气毛壬升夭长仁什片仆化仇币仍仅斤爪反介父从仑今凶分乏公仓月氏勿欠风丹匀乌勾凤六文亢方火为斗忆计订户认冗讥心尺引丑巴孔队办以允予邓劝双书幻玉刊未末示击打巧正扑卉扒功扔去甘世艾古节本术可丙左厉石右布夯戊龙平灭轧东卡北占凸卢业旧帅归旦目且叶甲申叮电号田由只叭史央兄叽叼叫叩叨另叹冉皿凹囚四生矢失乍禾丘付仗代仙们仪白仔他斥瓜乎丛令用甩印尔乐句匆册卯犯外处冬鸟务包饥主市立冯玄闪兰半汁汇头汉宁穴它讨写让礼训议必讯记永司尼民弗弘出辽奶奴召加皮边孕发圣对台矛纠母幼丝邦式迂刑戎动扛寺吉扣考托老巩圾执扩扫地场扬耳芋共芒亚芝朽朴机权过臣吏再协西压厌戌在百有存而页匠夸夺灰达列死成夹夷轨邪尧划迈毕至此贞师尘尖劣光当早吁吐吓虫曲团吕同吊吃因吸吗吆屿屹岁帆回岂则刚网肉年朱先丢廷舌竹迁乔迄伟传乒乓休伍伏优臼伐延仲件任伤价伦份华仰仿伙伪自伊血向似后行舟全会杀合兆企众爷伞创肌肋朵杂危旬旨旭负匈名各多争色壮冲妆冰庄庆亦刘齐交衣次产决亥充妄闭问闯羊并关米灯州汗污江汛池汝汤忙兴宇守宅字安讲讳军讶许讹论讼农讽设访诀寻那迅尽导异弛孙阵阳收阶阴防奸如妇妃好她妈戏羽观欢买红驮纤驯约级纪驰纫巡寿弄麦玖玛形进戒吞远违韧运扶抚坛技坏抠扰扼拒找批址扯走抄贡汞坝攻赤折抓扳抡扮抢孝坎均抑抛投坟坑抗坊抖护壳志块扭声把报拟却抒劫芙芜苇芽花芹芥芬苍芳严芦芯劳克芭苏杆杠杜材村杖杏杉巫极李杨求甫匣更束吾豆两酉丽医辰励否还尬歼来连轩步卤坚肖旱盯呈时吴助县里呆吱吠呕园旷围呀吨足邮男困吵串员呐听吟吩呛吻吹呜吭吧邑吼囤别吮岖岗帐财针钉牡告我乱利秃秀私每兵估体何佐佑但伸佃作伯伶佣低你住位伴身皂伺佛囱近彻役返余希坐谷妥含邻岔肝肛肚肘肠龟甸免狂犹狈角删条彤卵灸岛刨迎饭饮系言冻状亩况床库庇疗吝应这冷庐序辛弃冶忘闰闲间闷判兑灶灿灼弟汪沐沛汰沥沙汽沃沦汹泛沧没沟沪沈沉沁怀忧忱快完宋宏牢究穷灾良证启评补初社祀识诈诉罕诊词译君灵即层屁尿尾迟局改张忌际陆阿陈阻附坠妓妙妖姊妨妒努忍劲矣鸡纬驱纯纱纲纳驳纵纷纸纹纺驴纽奉玩环武青责现玫表规抹卦坷坯拓拢拔坪拣坦担坤押抽拐拖者拍顶拆拎拥抵拘势抱拄垃拉拦幸拌拧拂拙招坡披拨择抬拇拗其取茉苦昔苛若茂苹苗英苟苑苞范直茁茄茎苔茅枉林枝杯枢柜枚析板松枪枫构杭杰述枕丧或画卧事刺枣雨卖郁矾矿码厕奈奔奇奋态欧殴垄妻轰顷转斩轮软到非叔歧肯齿些卓虎虏肾贤尚旺具味果昆国哎咕昌呵畅明易咙昂迪典固忠呻咒咋咐呼鸣咏呢咄咖岸岩帖罗帜帕岭凯败账贩贬购贮图钓制知迭氛垂牧物乖刮秆和季委秉佳侍岳供使例侠侥版侄侦侣侧凭侨佩货侈依卑的迫质欣征往爬彼径所舍金刹命肴斧爸采觅受乳贪念贫忿肤肺肢肿胀朋股肮肪肥服胁周昏鱼兔狐忽狗狞备饰饱饲变京享庞店夜庙府底疟疙疚剂卒郊庚废净盲放刻育氓闸闹郑券卷单炬炒炊炕炎炉沫浅法泄沽河沾泪沮油泊沿泡注泣泞泻泌泳泥沸沼波泼泽治怔怯怖性怕怜怪怡学宝宗定宠宜审宙官空帘宛实试郎诗肩房诚衬衫视祈话诞诡询该详建肃录隶帚屉居届刷屈弧弥弦承孟陋陌孤陕降函限妹姑姐姓妮始姆迢驾叁参艰线练组绅细驶织驹终驻绊驼绍绎经贯契贰奏春帮玷珍玲珊玻毒型拭挂封持拷拱项垮挎城挟挠政赴赵挡拽哉挺括垢拴拾挑垛指垫挣挤拼挖按挥挪拯某甚荆茸革茬荐巷带草茧茵茶荒茫荡荣荤荧故胡荫荔南药标栈柑枯柄栋相查柏栅柳柱柿栏柠树勃要柬咸威歪研砖厘厚砌砂泵砚砍面耐耍牵鸥残殃轴轻鸦皆韭背战点虐临览竖省削尝昧盹是盼眨哇哄哑显冒映星昨咧昭畏趴胃贵界虹虾蚁思蚂虽品咽骂勋哗咱响哈哆咬咳咪哪哟炭峡罚贱贴贻骨幽钙钝钞钟钢钠钥钦钧钩钮卸缸拜看矩毡氢怎牲选适秒香种秋科重复竿段便俩贷顺修俏保促俄俐侮俭俗俘信皇泉鬼侵禹侯追俊盾待徊衍律很须叙剑逃食盆胚胧胆胜胞胖脉胎勉狭狮独狰狡狱狠贸怨急饵饶蚀饺饼峦弯将奖哀亭亮度迹庭疮疯疫疤咨姿亲音帝施闺闻闽阀阁差养美姜叛送类迷籽娄前首逆兹总炼炸烁炮炫烂剃洼洁洪洒柒浇浊洞测洗活派洽染洛浏济洋洲浑浓津恃恒恢恍恬恤恰恼恨举觉宣宦室宫宪突穿窃客诫冠诬语扁袄祖神祝祠误诱诲说诵垦退既屋昼屏屎费陡逊眉孩陨除险院娃姥姨姻娇姚娜怒架贺盈勇怠癸蚤柔垒绑绒结绕骄绘给绚骆络绝绞骇统耕耘耗耙艳泰秦珠班素匿蚕顽盏匪捞栽捕埂捂振载赶起盐捎捍捏埋捉捆捐损袁捌都哲逝捡挫换挽挚热恐捣壶捅埃挨耻耿耽聂恭莽莱莲莫莉荷获晋恶莹莺真框梆桂桔栖档桐株桥桦栓桃格桩校核样根索哥速逗栗贾酌配翅辱唇夏砸砰砾础破原套逐烈殊殉顾轿较顿毙致柴桌虑监紧党逞晒眠晓哮唠鸭晃哺晌剔晕蚌畔蚣蚊蚪蚓哨哩圃哭哦恩鸯唤唁哼唧啊唉唆罢峭峨峰圆峻贼贿赂赃钱钳钻钾铁铃铅缺氧氨特牺造乘敌秤租积秧秩称秘透笔笑笋债借值倚俺倾倒倘俱倡候赁俯倍倦健臭射躬息倔徒徐殷舰舱般航途拿耸爹舀爱豺豹颁颂翁胰脆脂胸胳脏脐胶脑脓逛狸狼卿逢鸵留鸳皱饿馁凌凄恋桨浆衰衷高郭席准座症病疾斋疹疼疲脊效离紊唐瓷资凉站剖竞部旁旅畜阅羞羔瓶拳粉料益兼烤烘烦烧烛烟烙递涛浙涝浦酒涉消涡浩海涂浴浮涣涤流润涧涕浪浸涨烫涩涌悖悟悄悍悔悯悦害宽家宵宴宾窍窄容宰案请朗诸诺读扇诽袜袖袍被祥课冥谁调冤谅谆谈谊剥恳展剧屑弱陵祟陶陷陪娱娟恕娥娘通能难预桑绢绣验继骏球琐理琉琅捧堵措描域捺掩捷排焉掉捶赦堆推埠掀授捻教掏掐掠掂培接掷控探据掘掺职基聆勘聊娶著菱勒黄菲萌萝菌萎菜萄菊菩萍菠萤营乾萧萨菇械彬梦婪梗梧梢梅检梳梯桶梭救曹副票酝酗厢戚硅硕奢盔爽聋袭盛匾雪辅辆颅虚彪雀堂常眶匙晨睁眯眼悬野啪啦曼晦晚啄啡距趾啃跃略蚯蛀蛇唬累鄂唱患啰唾唯啤啥啸崖崎崭逻崔帷崩崇崛婴圈铐铛铝铜铭铲银矫甜秸梨犁秽移笨笼笛笙符第敏做袋悠偿偶偎偷您售停偏躯兜假衅徘徙得衔盘舶船舵斜盒鸽敛悉欲彩领脚脖脯豚脸脱象够逸猜猪猎猫凰猖猛祭馅馆凑减毫烹庶麻庵痊痒痕廊康庸鹿盗章竟商族旋望率阎阐着羚盖眷粘粗粒断剪兽焊焕清添鸿淋涯淹渠渐淑淌混淮淆渊淫渔淘淳液淤淡淀深涮涵婆梁渗情惜惭悼惧惕惟惊惦悴惋惨惯寇寅寄寂宿窒窑密谋谍谎谐袱祷祸谓谚谜逮敢尉屠弹隋堕随蛋隅隆隐婚婶婉颇颈绩绪续骑绰绳维绵绷绸综绽绿缀巢琴琳琢琼斑替揍款堪塔搭堰揩越趁趋超揽堤提博揭喜彭揣插揪搜煮援搀裁搁搓搂搅壹握搔揉斯期欺联葫散惹葬募葛董葡敬葱蒋蒂落韩朝辜葵棒棱棋椰植森焚椅椒棵棍椎棉棚棕棺榔椭惠惑逼粟棘酣酥厨厦硬硝确硫雁殖裂雄颊雳暂雅翘辈悲紫凿辉敞棠赏掌晴睐暑最晰量鼎喷喳晶喇遇喊遏晾景畴践跋跌跑跛遗蛙蛛蜓蜒蛤喝鹃喂喘喉喻啼喧嵌幅帽赋赌赎赐赔黑铸铺链销锁锄锅锈锋锌锐甥掰短智氮毯氯鹅剩稍程稀税筐等筑策筛筒筏答筋筝傲傅牌堡集焦傍储皓皖粤奥街惩御循艇舒逾番释禽腊脾腋腔腕鲁猩猬猾猴惫然馈馋装蛮就敦斌痘痢痪痛童竣阔善翔羡普粪尊奠道遂曾焰港滞湖湘渣渤渺湿温渴溃溅滑湃渝湾渡游滋渲溉愤慌惰愕愣惶愧愉慨割寒富寓窜窝窖窗窘遍雇裕裤裙禅禄谢谣谤谦犀属屡强粥疏隔隙隘媒絮嫂媚婿登缅缆缉缎缓缔缕骗编骚缘瑟鹉瑞瑰瑙魂肆摄摸填搏塌鼓摆携搬摇搞塘摊聘斟蒜勤靴靶鹊蓝墓幕蓬蓄蒲蓉蒙蒸献椿禁楚楷榄想槐榆楼概赖酪酬感碍碘碑碎碰碗碌尴雷零雾雹辐辑输督频龄鉴睛睹睦瞄睫睡睬嗜鄙嗦愚暖盟歇暗暇照畸跨跷跳跺跪路跤跟遣蜈蜗蛾蜂蜕嗅嗡嗓署置罪罩蜀幌错锚锡锣锤锥锦键锯锰矮辞稚稠颓愁筹签简筷毁舅鼠催傻像躲魁衙微愈遥腻腰腥腮腹腺鹏腾腿鲍猿颖触解煞雏馍馏酱禀痹廓痴痰廉靖新韵意誊粮数煎塑慈煤煌满漠滇源滤滥滔溪溜漓滚溢溯滨溶溺粱滩慎誉塞寞窥窟寝谨褂裸福谬群殿辟障媳嫉嫌嫁叠缚缝缠缤剿静碧璃赘熬墙墟嘉摧赫截誓境摘摔撇聚慕暮摹蔓蔑蔡蔗蔽蔼熙蔚兢模槛榴榜榨榕歌遭酵酷酿酸碟碱碳磁愿需辖辗雌裳颗瞅墅嗽踊蜻蜡蝇蜘蝉嘛嘀赚锹锻镀舞舔稳熏箕算箩管箫舆僚僧鼻魄魅貌膜膊膀鲜疑孵馒裹敲豪膏遮腐瘩瘟瘦辣彰竭端旗精粹歉弊熄熔煽潇漆漱漂漫滴漾演漏慢慷寨赛寡察蜜寥谭肇褐褪谱隧嫩翠熊凳骡缩慧撵撕撒撩趣趟撑撮撬播擒墩撞撤增撰聪鞋鞍蕉蕊蔬蕴横槽樱橡樟橄敷豌飘醋醇醉磕磊磅碾震霄霉瞒题暴瞎嘻嘶嘲嘹影踢踏踩踪蝶蝴蝠蝎蝌蝗蝙嘿嘱幢墨镇镐镑靠稽稻黎稿稼箱篓箭篇僵躺僻德艘膝膛鲤鲫熟摩褒瘪瘤瘫凛颜毅糊遵憋潜澎潮潭鲨澳潘澈澜澄懂憔懊憎额翩褥谴鹤憨慰劈履豫缭撼擂操擅燕蕾薯薛薇擎薪薄颠翰噩橱橙橘整融瓢醒霍霎辙冀餐嘴踱蹄蹂蟆螃器噪鹦赠默黔镜赞穆篮篡篷篱儒邀衡膨雕鲸磨瘾瘸凝辨辩糙糖糕燃濒澡激懒憾懈窿壁避缰缴戴擦藉鞠藏藐檬檐檀礁磷霜霞瞭瞧瞬瞳瞩瞪曙蹋蹈螺蟋蟀嚎赡穗魏簧簇繁徽爵朦臊鳄癌辫赢糟糠燥懦豁臀臂翼骤藕鞭藤覆瞻蹦嚣镰翻鳍鹰瀑襟璧戳孽警蘑藻攀曝蹲蹭蹬巅簸簿蟹颤靡癣瓣羹鳖爆疆鬓壤馨耀躁蠕嚼嚷巍籍鳞魔糯灌譬蠢霸露霹躏黯髓赣囊镶瓤罐矗乂乜兀弋孑孓幺亓韦廿丏卅仄厄仃仉仂兮刈爻卞闩讣尹夬爿毋邗邛艽艿札叵匝丕匜劢卟叱叻仨仕仟仡仫仞卮氐犰刍邝邙汀讦讧讪讫尻阡尕弁驭匡耒玎玑邢圩圬圭扦圪圳圹扪圮圯芊芍芄芨芑芎芗亘厍夼戍尥乩旯曳岌屺凼囡钇缶氘氖牝伎伛伢佤仵伥伧伉伫囟汆刖夙旮刎犷犸舛凫邬饧汕汔汐汲汜汊忖忏讴讵祁讷聿艮厾阱阮阪丞妁牟纡纣纥纨玕玙抟抔圻坂坍坞抃抉芫邯芸芾苈苣芷芮苋芼苌苁芩芪芡芟苄苎苡杌杓杞杈忑孛邴邳矶奁豕忒欤轫迓邶忐卣邺旰呋呒呓呔呖呃旸吡町虬呗吽吣吲帏岐岈岘岑岚兕囵囫钊钋钌迕氙氚牤佞邱攸佚佝佟佗伽彷佘佥孚豸坌肟邸奂劬狄狁鸠邹饨饩饪饫饬亨庑庋疔疖肓闱闳闵羌炀沣沅沔沤沌沏沚汩汨沂汾沨汴汶沆沩泐怃怄忡忤忾怅忻忪怆忭忸诂诃诅诋诌诏诒孜陇陀陂陉妍妩妪妣妊妗妫妞姒妤邵劭刭甬邰纭纰纴纶纾玮玡玭玠玢玥玦盂忝匦坩抨拤坫拈垆抻劼拃拊坼坻坨坭抿坳耶苷苯苤茏苫苜苴苒苘茌苻苓茚茆茑茓茔茕茀苕枥枇杪杳枧杵枨枞枋杻杷杼矸砀刳奄瓯殁郏轭郅鸢盱昊昙杲昃咂呸昕昀旻昉炅咔畀虮咀呷黾呱呤咚咆咛呶呣呦咝岢岿岬岫帙岣峁刿迥岷剀帔峄沓囹罔钍钎钏钒钕钗邾迮牦竺迤佶佬佰侑侉臾岱侗侃侏侩佻佾侪佼佯侬帛阜侔徂刽郄怂籴瓮戗肼肽肱肫剁迩郇狙狎狍狒咎炙枭饯饴冽冼庖疠疝疡兖妾劾炜炖炘炝炔泔沭泷泸泱泅泗泠泺泖泫泮沱泯泓泾怙怵怦怛怏怍怩怫怿宕穹宓诓诔诖诘戾诙戽郓衩祆祎祉祇诛诜诟诠诣诤诧诨诩戕孢亟陔妲妯姗帑弩孥驽虱迦迨绀绁绂驷驸绉绌驿骀甾珏珐珂珑玳珀顸珉珈拮垭挝垣挞垤赳贲垱垌郝垧垓挦垠茜荚荑贳荜莒茼茴茱莛荞茯荏荇荃荟荀茗荠茭茨垩荥荦荨荩剋荪茹荬荮柰栉柯柘栊柩枰栌柙枵柚枳柞柝栀柢栎枸柈柁枷柽剌酊郦甭砗砘砒斫砭砜奎耷虺殂殇殄殆轱轲轳轶轸虿毖觇尜哐眄眍郢眇眊眈禺哂咴曷昴昱昵咦哓哔畎毗呲胄畋畈虼虻盅咣哕剐郧咻囿咿哌哙哚咯咩咤哝哏哞峙峣罘帧峒峤峋峥贶钚钛钡钣钤钨钫钯氡氟牯郜秕秭竽笈笃俦俨俅俪叟垡牮俣俚皈俑俟逅徇徉舢俞郗俎郤爰郛瓴胨胪胛胂胙胍胗胝朐胫鸨匍狨狯飑狩狲訇逄昝饷饸饹胤孪娈弈奕庥疬疣疥疭庠竑彦飒闼闾闿阂羑迸籼酋炳炻炽炯烀炷烃洱洹洧洌浃洇洄洙涎洎洫浍洮洵浒浔浕洳恸恓恹恫恺恻恂恪恽宥扃衲衽衿袂祛祜祓祚诮祗祢诰诳鸩昶郡咫弭牁胥陛陟娅姮娆姝姣姘姹怼羿炱矜绔骁骅绗绛骈耖挈珥珙顼珰珩珧珣珞琤珲敖恚埔埕埘埙埚挹耆耄埒捋贽垸捃盍荸莆莳莴莪莠莓莜莅荼莩荽莸荻莘莎莞莨鸪莼栲栳郴桓桡桎桢桤梃栝桕桁桧桅栟桉栩逑逋彧鬲豇酐逦厝孬砝砹砺砧砷砟砼砥砣剞砻轼轾辂鸫趸龀鸬虔逍眬唛晟眩眙哧哽唔晁晏鸮趵趿畛蚨蚜蚍蚋蚬蚝蚧唢圄唣唏盎唑崂崃罡罟峪觊赅钰钲钴钵钹钺钽钼钿铀铂铄铆铈铉铊铋铌铍铎氩氤氦毪舐秣秫盉笄笕笊笏笆俸倩俵偌俳俶倬倏恁倭倪俾倜隼隽倌倥臬皋郫倨衄颀徕舫釜奚衾胯胱胴胭脍胼朕脒胺鸱玺鸲狷猁狳猃狺逖桀袅饽凇栾挛亳疳疴疸疽痈疱痂痉衮凋颃恣旆旄旃阃阄訚阆恙粑朔郸烜烨烩烊剡郯烬涑浯涞涟娑涅涠浞涓浥涔浜浠浣浚悚悭悝悒悌悛宸窈剜诹冢诼袒袢祯诿谀谂谄谇屐屙陬勐奘牂蚩陲姬娠娌娉娲娩娴娣娓婀畚逡绠骊绡骋绥绦绨骎邕鸶彗耜焘舂琏琇麸揶埴埯捯掳掴埸埵赧埤捭逵埝堋堍掬鸷掖捽掊堉掸捩掮悫埭埽掇掼聃菁萁菘堇萘萋菽菖萜萸萑棻菔菟萏萃菏菹菪菅菀萦菰菡梵梿梏觋桴桷梓棁桫棂啬郾匮敕豉鄄酞酚戛硎硭硒硖硗硐硇硌鸸瓠匏厩龚殒殓殍赉雩辄堑眭眦啧晡晤眺眵眸圊喏喵啉勖晞唵晗冕啭畦趺啮跄蚶蛄蛎蛆蚰蛊圉蚱蛉蛏蚴啁啕唿啐唼唷啖啵啶啷唳唰啜帻崚崦帼崮崤崆赇赈赊铑铒铗铙铟铠铡铢铣铤铧铨铩铪铫铬铮铯铰铱铳铵铷氪牾鸹秾逶笺筇笸笪笮笠笥笤笳笾笞偾偃偕偈傀偬偻皑皎鸻徜舸舻舴舷龛翎脬脘脲匐猗猡猞猝斛猕馗馃馄鸾孰庹庾痔痍疵翊旌旎袤阇阈阉阊阋阍阏羟粝粕敝焐烯焓烽焖烷焗渍渚淇淅淞渎涿淖挲淠涸渑淦淝淬涪淙涫渌淄惬悻悱惝惘悸惆惚惇惮窕谌谏扈皲谑裆袷裉谒谔谕谖谗谙谛谝逯郿隈粜隍隗婧婊婕娼婢婵胬袈翌恿欸绫骐绮绯绱骒绲骓绶绺绻绾骖缁耠琫琵琶琪瑛琦琥琨靓琰琮琯琬琛琚辇鼋揳堞搽揸揠堙趄揖颉塄揿耋揄蛩蛰塆摒揆掾聒葑葚靰靸葳葺葸萼葆葩葶蒌萱戟葭楮棼椟棹椤棰赍椋椁椪棣椐鹁覃酤酢酡鹂厥殚殛雯雱辊辋椠辍辎斐睄睑睇睃戢喋嗒喃喱喹晷喈跖跗跞跚跎跏跆蛱蛲蛭蛳蛐蛔蛞蛴蛟蛘喁喟啾嗖喑嗟喽嗞喀喔喙嵘嵖崴遄詈嵎崽嵬嵛嵯嵝嵫幄嵋赕铻铼铿锃锂锆锇锉锏锑锒锔锕掣矬氰毳毽犊犄犋鹄犍嵇黍稃稂筚筵筌傣傈舄牍傥傧遑傩遁徨媭畲弑颌翕釉鹆舜貂腈腌腓腆腴腑腚腱鱿鲀鲂颍猢猹猥飓觞觚猱颎飧馇馊亵脔裒痣痨痦痞痤痫痧赓竦瓿啻颏鹇阑阒阕粞遒孳焯焜焙焱鹈湛渫湮湎湜渭湍湫溲湟溆湲湔湉渥湄滁愠惺愦惴愀愎愔喾寐谟扉裢裎裥祾祺谠幂谡谥谧遐孱弼巽骘媪媛婷巯翚皴婺骛缂缃缄彘缇缈缌缑缒缗飨耢瑚瑁瑜瑗瑄瑕遨骜韫髡塬鄢趔趑摅摁蜇搋搪搐搛搠摈彀毂搦搡蓁戡蓍鄞靳蓐蓦鹋蒽蓓蓖蓊蒯蓟蓑蒿蒺蓠蒟蒡蒹蒴蒗蓥颐楔楠楂楝楫楸椴槌楯皙榈槎榉楦楣楹椽裘剽甄酮酰酯酩蜃碛碓硼碉碚碇碜鹌辏龃龅訾粲虞睚嗪韪嗷嗉睨睢雎睥嘟嗑嗫嗬嗔嗝戥嗄煦暄遢暌跬跶跸跐跣跹跻蛸蜊蜍蜉蜣畹蛹嗣嗯嗥嗲嗳嗌嗍嗨嗐嗤嗵罨嵊嵩嵴骰锗锛锜锝锞锟锢锨锩锭锱雉氲犏歃稞稗稔筠筢筮筲筱牒煲敫徭愆艄觎毹貊貅貉颔腠腩腼腭腧塍媵詹鲅鲆鲇鲈稣鲋鲐肄鹐飕觥遛馐鹑亶瘃痱痼痿瘐瘁瘆麂裔歆旒雍阖阗阙羧豢粳猷煳煜煨煅煊煸煺滟溱溘漭滢溥溧溽裟溻溷滗滫溴滏滃滦溏滂滓溟滪愫慑慊鲎骞窦窠窣裱褚裨裾裰禊谩谪媾嫫媲嫒嫔媸缙缜缛辔骝缟缡缢缣骟耥璈瑶瑭獒觏慝嫠韬叆髦摽墁撂摞撄翥踅摭墉墒榖綦蔫蔷靺靼鞅靿甍蔸蔟蔺戬蕖蔻蓿斡鹕蓼榛榧榻榫榭槔榱槁槟槠榷僰酽酶酹厮碡碴碣碲磋臧豨殡霆霁辕蜚裴翡龇龈睿睽嘞嘈嘌嘁嘎暧暝踌踉蜞蜥蜮蝈蜴蜱蜩蜷蜿螂蜢嘘嘡鹗嘣嘤嘚嗾嘧罴罱幔嶂幛赙罂骷骶鹘锲锴锶锷锸锵镁镂犒箐箦箧箍箸箬箅箪箔箜箢箓毓僖儆僳僭劁僮魃魆睾艋鄱膈膑鲑鲔鲚鲛鲟獐觫雒夤馑銮塾麽瘌瘊瘘瘙廖韶旖膂阚鄯鲞粿粼粽糁槊鹚熘熥潢漕滹漯漶潋潴漪漉漳漩澉潍慵搴窨寤綮谮褡褙褓褛褊谯谰谲暨屣鹛嫣嫱嫖嫦嫚嫘嫡鼐翟瞀鹜骠缥缦缧缨骢缪缫耦耧瑾璜璀璎璁璋璇奭髯髫撷撅赭撸鋆撙撺墀聩觐鞑蕙鞒蕈蕨蕤蕞蕺瞢蕃蕲赜槿樯槭樗樘樊槲醌醅靥魇餍磔磙霈辘龉龊觑瞌瞋瞑嘭噎噶颙暹噘踔踝踟踒踬踮踯踺踞蝽蝾蝻蝰蝮螋蝓蝣蝼噗嘬颚噍噢噙噜噌噔颛幞幡嶙嶝骺骼骸镊镉镌镍镏镒镓镔稷箴篑篁篌篆牖儋徵磐虢鹞膘滕鲠鲡鲢鲣鲥鲧鲩獗獠觯馓馔麾廛瘛瘼瘢瘠齑羯羰遴糌糍糅熜熵熠澍澌潸潦潲鋈潟潼潺憬憧寮窳谳褴褟褫谵熨屦嬉勰戮蝥缬缮缯骣畿耩耨耪璞璟靛璠璘聱螯髻髭髹擀熹甏擞縠磬颞蕻鞘颟薤薨檠薏薮薜薅樾橛橇樵檎橹樽樨橼墼橐翮醛醐醍醚磲赝飙殪霖霏霓錾辚臻遽氅瞟瞠瞰嚄嚆噤暾蹀踹踵踽蹉蹁螨蟒螈螅螭螠螟噱噬噫噻噼罹圜镖镗镘镚镛镝镞镠氇氆憩穑篝篥篦篪篙盥劓翱魉魈徼歙膳膦膙鲮鲱鲲鲳鲴鲵鲷鲻獴獭獬邂鹧廨赟瘰廪瘿瘵瘴癃瘳斓麇麈嬴壅羲糗瞥甑燎燠燔燧濑濉潞澧澹澥澶濂褰寰窸褶禧嬖犟隰嬗颡缱缲缳璨璩璐璪螫擤壕觳罄擢薹鞡鞬薷薰藓藁檄檩懋醢翳礅磴鹩龋龌豳壑黻嚏嚅蹑蹒蹊蟥螬螵疃螳蟑嚓羁罽罾嶷黜黝髁髀镡镢镣镦镧镩镪镫罅黏簌篾篼簖簋鼢黛儡鹪鼾皤魍龠繇貘邈貔臌膻臆臃鲼鲽鳀鳃鳅鳇鳊螽燮鹫襄糜縻膺癍麋懑濡濮濞濠濯蹇謇邃襁檗擘孺隳嬷蟊鹬鍪鏊鳌鬈鬃瞽鞯鞨鞫鞧鞣藜藠藩醪蹙礓燹餮瞿曛颢曜躇蹚鹭蟛蟪蟠蟮鹮黠黟髅髂镬镭镯馥簟簪鼬雠艟鳎鳏鳐癞癔癜癖糨蹩鎏懵彝邋鬏攉攒鞲鞴藿蘧蘅麓醮醯酃霪霭霨黼嚯蹰蹶蹽蹼蹴蹾蹿蠖蠓蟾蠊黢髋髌镲籀籁齁魑艨鳓鳔鳕鳗鳙麒鏖羸瀚瀣瀛襦谶襞骥缵瓒攘蘩蘖醴霰酆矍曦躅鼍巉黩黥黪镳镴黧纂璺鼯臜鳜鳝鳟獾孀骧瓘鼙醺礴颦曩鳢癫麝夔爝灏禳鐾羼蠡耱懿蘸鹳霾氍饕躐髑镵穰饔鬻鬟趱攫攥颧躜鼹癯麟蠲蠹躞衢鑫灞襻纛鬣攮囔馕戆爨齉亍尢彳卬殳毌邘戋圢氕伋仝冮氿汈氾忉宄讱扞圲圫芏芃朳朸邨吒吖屼屾辿钆仳伣伈癿甪邠犴冱邡闫汋讻孖纩玒玓玘玚刬坜坉扽坋扺毐芰芣苊苉芘芴芠芤杕杙杄杧杩尪尨轪坒芈旴旵呙岍岠岜呇冏觃岙伾伭佖伲佁飏狃闶汧汫沄沘汭沇忮忳忺祃诇邲诎诐屃岊阽阼妧妘纮驲纻纼玤玞玱玟邽邿坥坰坬坽弆耵茋苧苾苠枅枘枍矼矻匼旿昇昄昒昈咉咇咍岵岽岨岞峂囷钐钔钖牥佴垈侁侹佸佺隹侂佽侘郈舠郐郃攽肭肸肷狉狝饳忞於炌炆泙沺泂泜泃泇怊峃穸祋祊鸤弢弨陑陎卺乸妭姈迳叕驵驺绋绐砉耔玶珇珅珋玹珌玿韨垚垯垙垲埏垍耇鿍垎垴垟垞挓垵垏拶荖荁荙荛茈茽荄茺荓茳茛荭柷柃柊枹栐柖郚剅迺厖砆砑砄耏奓轵轷轹轺昺昽盷咡咺昳昣哒昤昫昡咥昪虷虸哃峘耑峛峗峧帡钘钜钪钬钭矧秬俫舁俜俙俍垕衎舣弇侴鸧胠胈胩胣朏飐訄饻庤疢炣炟洭洘洓洿泚浈浉洸洑洢洈洚洺洨浐洴洣恔宬窀扂袆祏祐祕叚陧陞娀姞姱姤姶姽枲绖骃彖骉恝珪珛珹琊玼珖珽珦珫珒珢珕珝埗垾垺埆垿埌埇莰茝鄀莶莝莙栻桠桄梠栴梴栒酎酏砵砠砫砬硁恧翃郪辀辁剕赀哢晅晊唝哳哱冔晔晐晖畖蚄蚆帱崁峿崄帨崀赆钷眚甡笫倻倴脩倮倕倞倓倧衃虒舭舯舥瓞鬯鸰脎朓胲虓鱽狴峱狻眢勍痄疰痃竘羖羓桊敉烠烔烶烻涍浡浭浬涄涢涐浰浟浛浼浲涘悈悃悢宧窅窊窎扅扆袪袗袯祧隺堲疍陴烝砮哿翀翂剟绤骍琎珸珵琄琈琀珺掭堎堐埼掎埫堌晢掞埪壸聍菝萚菥莿勚萆菂菍菼萣菉梼梽桲梾桯梣梌桹敔厣硔鿎硙硚硊硍勔龁逴唪啫翈晙畤趼跂蛃蚲蚺啴崧崟崞崒崌崡铏铕铖铘铚铞铥铴牻牿稆笱笯偰偡鸺偭偲偁鄅偓徛衒舳舲鸼悆鄃瓻脶脞脟鱾猇猊猄觖庱庼庳痓竫堃阌羝羕焆烺焌淏淟淜淴淯湴涴惛惔悰惙寁逭袼裈祲谞艴弸弶隃婞娵婼媖婳婍婌婫婤婘婠绹骕絜珷琲琡琟琔琭堾堼揕堧喆堨塅堠絷葜惎萳葙靬葴蒇蒈鄚蒉蓇萩蒐葰葎鄑蒎葖蒄萹棤棽棫椓椑鹀椆棓棬棪椀楗甦酦觌奡皕硪欹詟辌棐龂黹牚睎晫晪晱蛑畯斝喤崶嵁崾嵅崿嵚翙圌圐赑淼赒鿏铹铽锊锍锎锓犇颋稌筀筘筜筥筅傃傉翛傒傕舾畬脿腘腙腒鲃猰猯馉凓鄗廋廆鄌粢遆旐焞欻溚溁湝渰湓渟溠渼溇湣湑溞愐愃敩甯棨扊裣祼婻媆媞媓媂媄毵矞缊缐骙瑃瑓瑅瑆瑖瑝瑔瑀瑳瑂嶅瑑遘髢塥堽赪摛塝搒搌蒱蒨蓏蔀蓢蓂蒻蓣椹楪榃榅楒楞楩榇椸楙歅碃碏碈硿鄠辒龆觜暕鹍暅跱蜐蜎嵲赗骱锖锘锳锧锪锫锬稑稙筻筼筶筦筤傺鹎僇艅艉谼貆腽腨腯鲉鲊鲌鲏雊猺飔觟馌裛廒瘀瘅鄘鹒鄜麀鄣阘煁煃煴煋煟煓滠溍溹滆滉溦溵漷滧滘滍愭慥慆塱裼禋禔禘禒谫鹔愍嫄媱戤勠戣缞耤瑧瑨瑱瑷瑢斠摏墕墈墐墘摴銎墚撖靽鞁蔌蔈蓰蔹蔊嘏榰榑槚槜榍疐酺酾酲酴碶碨碹碥劂夥瞍鹖跽蜾幖嶍圙锺锼锽锾锿镃镄镅馝鹙箨箖劄僬僦僔僎槃鲒鲕鲖鲗鲘鲙夐獍飗凘廑廙瘗瘥瘕鲝鄫熇漹漖潆漤潩漼漴漈漋漻慬窬窭褕禛禚隩嫕嫭嫜嫪麹璆漦叇墣墦墡劐薁蕰蔃鼒槱鹝磏磉殣慭霅暵暲暶踦踣蝘蝲蝤噇噂噀罶嶲嶓嶟嶒镆镈镋镎镕稹儇皞皛艎艏鹟鲦鲪鲬橥觭鹠鹡糇糈翦鹢鹣熛潖潵澂澛瑬潽潾潏憭憕戭褯禤嫽遹璥璲璒憙擐鄹薳鞔黇蕗薢蕹橞橑橦醑觱磡磜豮鹾虤暿曌曈蹅踶螗疁幪嶦馞穄篚篯簉鼽衠盦螣縢鲭鲯鲰鲺鲹亸癀瘭羱糒燋熻燊燚燏濩濋澪澽澴澭澼憷憺懔黉嬛鹨翯璱璬璮髽擿薿薸檑櫆檞醨繄磹磻瞫瞵蹐蟏镤镥镨矰穙穜穟簕簃簏儦魋斶艚谿鲾鲿鳁鳂鳈鳉獯馘襕襚螱甓嬬嬥瓀釐鬶爇鞳鞮藟藦藨鹲檫黡礞礌蹢蹜蟫嚚髃镮镱酂馧簠簝簰鼫鼩皦臑鳑鳒鹱鹯癗旞翷冁瀔瀍瀌襜嚭鬷醭蹯蠋翾鳘儳儴鼗鳚鳛麑麖蠃彟嬿鬒蘘欂醵颥甗巇酅髎犨爔瀱瀹瀼瀵襫孅骦耰瓖鬘趯罍鼱鳠鳡鳣爟爚灈韂糵蘼礵鹴躔皭龢鳤亹籥鼷玃醾齇觿蠼"
common_trad = converter.convert(common_simp)
common_chars = set(common_simp + common_trad)

def recursively_find_chinese(text: str) -> str:
    return "".join(re.findall(r'[\u4e00-\u9fff]', text))

def has_pua_characters(text: str) -> bool:
    return any('\ue000' <= char <= '\uf8ff' for char in text)

def try_repair_mojibake(s: str) -> str:
    if not s:
        return s

    best_str = s
    best_score = sum(1 for c in s if c in common_chars)
    
    s_chinese = recursively_find_chinese(s)
    s_non_ascii = [c for c in s if ord(c) > 127]
    if s_chinese and len(s_non_ascii) > 0:
        chinese_ratio = len(s_chinese) / len(s_non_ascii)
        if chinese_ratio >= 0.8 and not has_pua_characters(s):
            if best_score >= len(s_chinese) * 0.5:
                return s
    
    candidates = []
    
    # Try recovering from various single-byte encodings back to multi-byte encodings
    single_byte_encs = ['latin1', 'cp1252', 'cp1250', 'cp1254', 'cp1251', 'cp1253', 'cp1257', 'cp1258', 'macroman']
    multi_byte_decs = ['gb18030', 'big5']
    for enc in single_byte_encs:
        for dec in multi_byte_decs:
            try:
                candidates.append(s.encode(enc).decode(dec))
            except Exception:
                pass

    # Multi-byte cross-decoding
    try:
        candidates.append(s.encode('gb18030').decode('big5'))
    except Exception:
        pass
    try:
        candidates.append(s.encode('big5').decode('gb18030'))
    except Exception:
        pass

    for cand in candidates:
        cand_chinese = recursively_find_chinese(cand)
        s_chinese = recursively_find_chinese(s)
        
        cand_score = sum(1 for c in cand if c in common_chars)
        
        if len(cand_chinese) > len(s_chinese):
            if cand_score > best_score:
                best_str = cand
                best_score = cand_score
        elif len(cand_chinese) == len(s_chinese) and len(cand_chinese) > 0:
            if cand_score > best_score:
                best_str = cand
                best_score = cand_score
        elif has_pua_characters(s) and not has_pua_characters(cand):
            if len(cand_chinese) >= len(s_chinese) - 1:
                best_str = cand
                best_score = cand_score
                
    best_str = "".join(c for c in best_str if not ('\ue000' <= c <= '\uf8ff'))
    return best_str


# === String Cleaning and Text Normalization ===
def remove_unwanted_substrings(name: str) -> str:
    patterns = [
        r"[（(]珍藏老歌\s*https?[:：]?/?/?blog\.sina\.com\.cn[uU]?\d+[)）]",
        r"[（(]?httpblog\.sina\.com\.cn[uU]?\d+[)）]?",
        r"[（(]?https?[:：]?/?/?blog\.sina\.com\.cn/u/\d+[)）]?",
        r"珍藏老歌\s*httpblog\.sina\.com\.cn[uU]?\d+",
        r"https?[:：]?/?/?blog\.sina\.com\.cn[uU]?\d+",
        r"[（(]?珍藏老歌.*?$",
        r"[（(]（更多資源.*?$",
        r"【.*?】",
        r"（.*?音樂網.*?）",
        r"\(by.*?\)",
        r"\[?www\..*?\]?",
        r"[\(\（\[\【]\s*(?:本作品[聲声]明|[權权]利保留|[違违]者必究|著作[權权]|本[音音][樂乐]作品|此版本[爲為]正式[授权權]|[該该]歌曲|未[經经]|版[權权]|[授权權]|禁止|[發发]行方|正版).*?[\]\）\)\】]",
        r"[\(\（\[\【]\s*未經.*?[\]\）\)\】]",
        r"[\(\（\[\【]\s*未经.*?[\]\）\)\】]",
        r"[\(\（\[\【]\s*版權.*?[\]\）\)\】]",
        r"[\(\（\[\【]\s*版权.*?[\]\）\)\】]",
        # Advanced promo removals
        r"愛音悅網[：:]?(?:www\.)?aiyiny\.com",
        r"愛音悅網",
        r"愛音樂網",
        r"音樂網",
        r"愛音吧",
        r"論壇",
        r"(?:www\.)?aiyiny\.com",
        r"\b(?:www\.)?[a-zA-Z0-9\-]+\.(?:com|cn|net|org)\b",
    ]
    for pat in patterns:
        name = re.sub(pat, '', name, flags=re.IGNORECASE)
    # Compress multi-spaces
    name = re.sub(r'\s{2,}', ' ', name)
    return name.strip()

def clean_text(text: str) -> str:
    text = try_repair_mojibake(text)
    text = converter.convert(text)  # Simplified to Traditional Chinese
    text = remove_unwanted_substrings(text)
    text = re.sub(r'[\\/*?:"<>|]', '', text) # Remove illegal filename chars
    return text.strip()

def sanitize_folder_name(name: str) -> str:
    name = re.sub(r'[\\/:*?"<>|【】＋+]', '', name)
    return name.strip()

def normalize_track_number(track_raw: str) -> str:
    if not track_raw:
        return "01"
    match = re.search(r'(\d+)', str(track_raw).strip())
    if not match:
        return "01"
    return match.group(1).zfill(2)

def clean_genre(genre_str: str) -> str:
    if not genre_str:
        return ""
    promo_patterns = [r'www\.', r'\.com', r'\.net', r'\.cn', r'下載', r'資源', r'愛音吧', r'音樂網', r'論壇']
    for pat in promo_patterns:
        if re.search(pat, genre_str, re.IGNORECASE):
            return ""
    return genre_str.strip()

def normalize_for_match(text: str) -> str:
    if not text:
        return ""
    text = converter.convert(text)  # Convert to Traditional
    text = re.sub(r'\s+', '', text).lower()
    return text

def get_track_number_from_filename(filename: str) -> str:
    m = re.match(r'^(\d+)[\s,.\-]*', filename)
    if m:
        return m.group(1).zfill(2)
    return ""

def clean_album_name(album: str) -> str:
    # First, remove quality/format keywords
    pat = r'\s*(?:HQCDII|HQCDⅡ|HQCD|HQⅡ|HQ|頭版|头版|限量|低速|原抓|整軌|整轨|分軌|分轨|WAV|APE|FLAC|24K|黃金直刻|黄金直刻|特別版|特别版|特別|特别|精選|精选|DTS-ES\d\.\d|DTS-ES|DTS|SACD|MQA-CD|MQA|DSD|\+)(?![A-Za-z0-9])'
    album_clean = re.sub(pat, '', album, flags=re.IGNORECASE)
    
    # Save bracketed contents
    brackets = re.findall(r'[【（《(\[{](.*?)[】）》)\]}]', album_clean)
    
    # Then, remove bracketed content
    for pattern in [r'【[^】]*】', r'（[^）]*）', r'《[^》]*》', r'\([^)]*\)', r'\[[^\]]*\]', r'\{[^}]*\}']:
        album_clean = re.sub(pattern, '', album_clean)
        
    cleaned = album_clean.strip(' -—_.')
    
    # If cleaned is empty or generic, fall back to first valid bracketed content
    if not cleaned or cleaned in {"专辑", "專輯", "CD", "CD1", "CD2", "CD3", "CD4", "CD5", "DISC", "DISC1", "DISC2", "DISC3"}:
        for b in brackets:
            b_clean = re.sub(pat, '', b, flags=re.IGNORECASE).strip(' -—_.')
            if b_clean and b_clean.lower() not in {"wav", "flac", "ape", "cue", "dts", "整轨", "分轨", "hqcd", "sacd"}:
                return b_clean
                
    return cleaned

def safe_rename(src: Path, dst: Path):
    if src.resolve() == dst.resolve() and src.name != dst.name:
        # Case-only rename on Windows
        temp_path = src.parent / f"{src.stem}_temp_rename_{src.suffix}"
        if temp_path.exists():
            temp_path.unlink()
        src.rename(temp_path)
        temp_path.rename(dst)
    else:
        if dst.exists() and src.resolve() != dst.resolve():
            counter = 1
            while True:
                new_dst = dst.parent / f"{dst.stem}_{counter}{dst.suffix}"
                if not new_dst.exists():
                    dst = new_dst
                    break
                counter += 1
        src.rename(dst)

# === Folder Name Parsing (Fallback when no CUE) ===
def parse_folder_name(folder_name: str) -> tuple[str, str, str]:
    artist = "Unknown Artist"
    year = ""
    album = "Unknown Album"
    
    # 1. Extract year first
    year_match = re.search(r'(?<!\d)(19\d{2}|20\d{2})(?!\d)', folder_name)
    if year_match:
        year = year_match.group(1)
        folder_name = folder_name.replace(year, "")
        
    # 2. Check for 《 》
    album_match = re.search(r'《(.*?)》', folder_name)
    if album_match:
        album_raw = album_match.group(1)
        album = clean_album_name(album_raw)
        artist_raw = folder_name.split('《')[0].strip(' -—_.')
        if artist_raw:
            artist_parts = [p.strip() for p in re.split(r'[-—_]', artist_raw) if p.strip()]
            if len(artist_parts) >= 2:
                artist = artist_parts[0]
            else:
                artist = artist_raw
    else:
        # Split by dash/hyphen/underscore (strip brackets first to avoid splitting inside e.g. [24-bit])
        temp_name = folder_name
        for pattern in [r'【[^】]*】', r'（[^）]*）', r'\[[^\]]*\]', r'\{[^}]*\}', r'\([^)]*\)']:
            temp_name = re.sub(pattern, '', temp_name)
        parts = [p.strip() for p in re.split(r'[-—_]', temp_name) if p.strip()]
        if len(parts) >= 2:
            artist = parts[0]
            album_raw = parts[1]
            album = clean_album_name(album_raw)
        else:
            # Try to split by space if no dash/hyphen
            space_parts = [p.strip() for p in re.split(r'\s+', folder_name) if p.strip()]
            if len(space_parts) >= 2:
                artist = space_parts[0]
                album_raw = " ".join(space_parts[1:])
                album = clean_album_name(album_raw)
            else:
                artist = folder_name.strip(' -—_.')
                album = "Unknown Album"
                
    return clean_text(artist.strip(' -—_.')), year, clean_text(album.strip(' -—_.'))

# === CUE Decoding & Parsing ===
def is_utf8_bom(file_path: Path) -> bool:
    with open(file_path, 'rb') as f:
        return f.read(3) == b'\xef\xbb\xbf'

def detect_and_convert_cue(cue_path: Path) -> str:
    if is_utf8_bom(cue_path):
        with open(cue_path, 'r', encoding='utf-8-sig') as f:
            return try_repair_mojibake(f.read())
    with open(cue_path, 'rb') as f:
        raw = f.read()
        enc = chardet.detect(raw)['encoding'] or 'utf-8'
        enc_lower = enc.lower()
        single_byte_prefixes = ('iso-8859-', 'windows-125', 'cp125', 'latin', 'ascii', 'mac-')
        if any(enc_lower.startswith(p) for p in single_byte_prefixes) or enc_lower == 'macroman':
            try:
                decoded = raw.decode('gb18030')
            except UnicodeDecodeError:
                try:
                    decoded = raw.decode('big5')
                except UnicodeDecodeError:
                    try:
                        decoded = raw.decode(enc)
                    except UnicodeDecodeError:
                        decoded = raw.decode('gb18030', errors='replace')
        else:
            try:
                decoded = raw.decode(enc)
            except UnicodeDecodeError:
                decoded = raw.decode('gb18030', errors='replace')
    decoded = try_repair_mojibake(decoded)
    return converter.convert(decoded)

def clean_track_title(title: str) -> str:
    title = re.sub(r'^\d+[\s,.\-]*', '', title)
    return title.strip()

def parse_cue(content: str) -> dict:
    lines = content.splitlines()
    performer = ""
    album = ""
    date = ""
    genre = ""
    
    tracks = []
    current_file = None
    current_track = None
    
    global_performer = ""
    global_title = ""
    
    for line in lines:
        line = line.strip()
        upper_line = line.upper()
        
        if upper_line.startswith("REM DATE"):
            date = line.partition("DATE")[2].strip().strip('"')
        elif upper_line.startswith("REM GENRE"):
            genre = clean_genre(line.partition("GENRE")[2].strip().strip('"'))
        elif upper_line.startswith("PERFORMER") and not current_track:
            val = line.partition(" ")[2].strip('" ')
            if not global_performer:
                global_performer = val
        elif upper_line.startswith("TITLE") and not current_track:
            val = line.partition(" ")[2].strip('" ')
            if not global_title:
                global_title = val
        elif upper_line.startswith("FILE"):
            match = re.match(r'FILE\s+"?(.*?)"?\s+WAVE', line, re.IGNORECASE)
            if match:
                current_file = match.group(1).strip()
        elif upper_line.startswith("TRACK"):
            parts = line.split()
            track_num = parts[1]
            if current_track:
                tracks.append(current_track)
            current_track = {
                'number': track_num,
                'title': '',
                'performer': '',
                'index': '',
                'file': current_file
            }
        elif upper_line.startswith("TITLE") and current_track and not current_track['title']:
            current_track['title'] = line.partition(" ")[2].strip('" ')
        elif upper_line.startswith("PERFORMER") and current_track and not current_track['performer']:
            current_track['performer'] = line.partition(" ")[2].strip('" ')
        elif upper_line.startswith("INDEX 01") and current_track:
            current_track['index'] = line.split()[2]
            
    if current_track:
        tracks.append(current_track)
        
    first_file = tracks[0]['file'] if (tracks and tracks[0]['file']) else None
    
    return {
        'audio_file': first_file,
        'tracks': tracks,
        'performer': global_performer,
        'album': global_title,
        'date': date,
        'genre': genre
    }

# === Online Cover Art Search ===
def download_url(url: str, save_path: Path) -> bool:
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15) as response:
            with open(save_path, 'wb') as f:
                f.write(response.read())
        return True
    except Exception as e:
        print(f"  ⚠️ Download error from {url}: {e}")
        return False

def search_itunes_cover(artist: str, album: str) -> str:
    query = f"{artist} {album}"
    url = f"https://itunes.apple.com/search?term={urllib.parse.quote(query)}&media=music&entity=album&limit=3"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
            results = data.get('results', [])
            for res in results:
                artwork_url = res.get('artworkUrl100')
                if artwork_url:
                    high_res_url = artwork_url.replace("100x100bb.jpg", "1000x1000bb.jpg")
                    return high_res_url
    except Exception as e:
        print(f"  ⚠️ iTunes cover search error: {e}")
    return None

def search_netease_cover(artist: str, album: str) -> str:
    query = f"{artist} {album}"
    url = f"https://music.163.com/api/search/get/web?s={urllib.parse.quote(query)}&type=10&limit=3"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
            if data.get('code') == 200:
                result = data.get('result', {})
                albums = result.get('albums', [])
                for alb in albums:
                    pic_url = alb.get('picUrl')
                    if pic_url:
                        return pic_url
    except Exception as e:
        print(f"  ⚠️ NetEase cover search error: {e}")
    return None

def fetch_online_cover(artist: str, album: str, folder_path: Path) -> Path:
    # 1. Try iTunes Search API
    print(f"  🔍 Searching iTunes API for cover art ({artist} - {album})...")
    cover_url = search_itunes_cover(artist, album)
    if cover_url:
        target_path = folder_path / "cover.jpg"
        print(f"  🖼️ Found cover on iTunes: {cover_url}")
        if download_url(cover_url, target_path):
            return target_path
            
    # 2. Try NetEase Cloud Music API
    print(f"  🔍 Searching NetEase Cloud Music API for cover art ({artist} - {album})...")
    cover_url = search_netease_cover(artist, album)
    if cover_url:
        target_path = folder_path / "cover.jpg"
        print(f"  🖼️ Found cover on NetEase: {cover_url}")
        if download_url(cover_url, target_path):
            return target_path
            
    print(f"  ⚠️ No online cover found for: {artist} - {album}")
    return None

# === Audio Processing Utilities ===
def get_audio_duration(audio_path: Path) -> float:
    result = subprocess.run(
        [FFMPEG_PATH, '-i', str(audio_path)],
        stderr=subprocess.PIPE, stdout=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        text=True, errors='ignore'
    )
    match = re.search(r'Duration: (\d+):(\d+):([\d.]+)', result.stderr)
    if not match:
        return 0.0
    h, m, s = map(float, match.groups())
    return h * 3600 + m * 60 + s

def cue_time_to_seconds(timestamp: str) -> float:
    mm, ss, ff = map(int, timestamp.split(":"))
    return mm * 60 + ss + ff / 75

def find_cover_image(directory: Path) -> Path:
    image_files = []
    priority_files = []
    for path in directory.iterdir():
        if path.suffix.lower() in {'.jpg', '.jpeg', '.png'}:
            stem_lower = path.stem.lower()
            if stem_lower in {'cover', '封面'}:
                priority_files.append(path)
            image_files.append(path)
    return priority_files[0] if priority_files else image_files[0] if image_files else None

def write_audio_tags(file_path: Path, title: str, artist: str, album: str, year: str, track_no: str, album_artist: str, genre: str = "", cover_path: Path = None):
    # Normalize year to strictly 4 digits (e.g. 19xx or 20xx)
    if year:
        year_match = re.search(r'\b(19\d{2}|20\d{2})\b', str(year))
        year = year_match.group(1) if year_match else ""

    suffix = file_path.suffix.lower()
    if suffix == '.flac':
        try:
            audio = FLAC(file_path)
            
            # Clean unwanted/promotional tags in existing keys
            promo_keys_to_delete = []
            for k, val_list in list(audio.items()):
                k_lower = k.lower()
                if any(x in k_lower for x in ['comment', 'website', 'url', 'contact', 'description', 'composer']):
                    promo_keys_to_delete.append(k)
                    continue
                for val in val_list:
                    if any(x in str(val).lower() for x in ['www.', '.com', '.net', '.cn', '下載', '資源', '愛音吧', '音樂網', '論壇']):
                        promo_keys_to_delete.append(k)
                        break
            for k in promo_keys_to_delete:
                del audio[k]
                
            # Determine final genre
            final_genre = clean_genre(genre)
            if not final_genre:
                existing_genre_list = audio.get('genre')
                if existing_genre_list:
                    cleaned_existing = clean_genre(existing_genre_list[0])
                    if cleaned_existing:
                        final_genre = cleaned_existing
            if not final_genre:
                final_genre = "Pop"
                
            # Write tags
            audio["title"] = [clean_text(title)]
            audio["artist"] = [clean_text(artist)]
            audio["album"] = [clean_text(album)]
            audio["albumartist"] = [clean_text(album_artist)]
            
            if year:
                audio["date"] = [str(year)]
            if track_no:
                audio["tracknumber"] = [normalize_track_number(track_no)]
            if final_genre:
                audio["genre"] = [final_genre]
                
            # Embed cover art
            if cover_path and cover_path.exists():
                audio.clear_pictures()
                pic = Picture()
                pic.data = open(cover_path, "rb").read()
                pic.type = 3 # Front cover
                pic.mime = 'image/jpeg' if cover_path.suffix.lower() in ('.jpg', '.jpeg') else 'image/png'
                audio.add_picture(pic)
                
            audio.save()
        except Exception as e:
            print(f"⚠️ FLAC Tagging error on {file_path.name}: {e}")
            
    elif suffix in {'.wav', '.wave'}:
        try:
            audio = WAVE(file_path)
            if audio.tags is None:
                audio.add_tags()
                
            # Clean unwanted tags
            remove_frames = {'TCOM', 'COMM', 'TPOS', 'TDRC'}
            for frame_id in list(audio.tags.keys()):
                if frame_id in remove_frames or frame_id.startswith(('COMM:', 'TXXX:')):
                    del audio.tags[frame_id]
                    
            # Clean existing TCON if it's promotional
            existing_tcon = audio.tags.get('TCON')
            if existing_tcon:
                cleaned_existing = clean_genre(str(existing_tcon))
                if not cleaned_existing:
                    del audio.tags['TCON']
                    
            # Determine final genre
            final_genre = clean_genre(genre)
            if not final_genre:
                if 'TCON' not in audio.tags:
                    final_genre = "Pop"
                    
            # Write tags
            audio.tags.add(TIT2(encoding=3, text=clean_text(title)))
            audio.tags.add(TPE1(encoding=3, text=clean_text(artist)))
            audio.tags.add(TALB(encoding=3, text=clean_text(album)))
            audio.tags.add(TPE2(encoding=3, text=clean_text(album_artist)))
            
            if year:
                audio.tags.add(TYER(encoding=3, text=year))
                
            if track_no:
                audio.tags.add(TRCK(encoding=3, text=normalize_track_number(track_no)))
                
            if final_genre:
                audio.tags.add(TCON(encoding=3, text=final_genre))
                
            # Clean existing APIC frames to keep at most one clean cover
            apic_keys = [k for k in audio.tags.keys() if k.startswith('APIC')]
            if (cover_path and cover_path.exists()) or len(apic_keys) > 1:
                for k in apic_keys:
                    del audio.tags[k]
                apic_keys = []
                
            # Embed cover art if not already present
            if not apic_keys and cover_path and cover_path.exists():
                mime_type = 'image/jpeg' if cover_path.suffix.lower() in ('.jpg', '.jpeg') else 'image/png'
                with open(cover_path, 'rb') as f:
                    cover_data = f.read()
                audio.tags.add(APIC(
                    encoding=3,
                    mime=mime_type,
                    type=3,
                    desc=u'',
                    data=cover_data
                ))
                
            audio.save()
        except Exception as e:
            print(f"⚠️ Tagging error on {file_path.name}: {e}")

# === CUE Splitting Pipeline ===
def split_cue_file(cue_info: dict, cue_path: Path, album_artist: str, year: str, album: str, genre: str):
    audio_file = cue_info['audio_file']
    audio_dir = cue_path.parent
    full_audio_path = audio_dir / audio_file
    
    # Tolerant audio file lookup if specified file doesn't exist
    if not full_audio_path.exists():
        candidates = list(audio_dir.glob("*.wav")) + list(audio_dir.glob("*.flac")) + list(audio_dir.glob("*.ape")) + list(audio_dir.glob("*.dts"))
        if candidates:
            # Pick largest audio file as the most likely source
            full_audio_path = max(candidates, key=lambda p: p.stat().st_size)
            print(f"⚠️ Cue specifies '{audio_file}' but it was not found. Using largest audio file: {full_audio_path.name}")
        else:
            print(f"❌ No source audio file found for CUE: {cue_path}")
            return False
            
    # Rename original unsplit file to a temp name to avoid filename conflicts during split
    original_audio_path = full_audio_path
    temp_source_path = audio_dir / f"_unsplit_source_{full_audio_path.suffix}"
    try:
        if temp_source_path.exists():
            temp_source_path.unlink()
        safe_rename(full_audio_path, temp_source_path)
        full_audio_path = temp_source_path
    except Exception as e:
        print(f"⚠️ Failed to rename unsplit source file for safety: {e}")
            
    total_duration = get_audio_duration(full_audio_path)
    cover_path = find_cover_image(audio_dir)
    
    success = True
    for i, track in enumerate(cue_info['tracks']):
        start = cue_time_to_seconds(track['index'])
        end = cue_time_to_seconds(cue_info['tracks'][i+1]['index']) if i+1 < len(cue_info['tracks']) else total_duration
        duration = end - start
        
        track_title = clean_text(track['title']) if track['title'] else f"Track {track['number']}"
        track_artist = clean_text(track['performer']) if track['performer'] else album_artist
        
        # Target output filename format: Artist - Title.wav
        filename = f"{track_artist} - {track_title}.wav"
        out_path = audio_dir / clean_text(filename)
        
        cmd = [
            FFMPEG_PATH,
            '-ss', str(start),
            '-t', f"{duration:.3f}",
            '-i', str(full_audio_path.resolve()),
            '-acodec', 'pcm_s16le',
            '-y', str(out_path.resolve())
        ]
        
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, cwd=audio_dir, check=True)
            write_audio_tags(
                file_path=out_path,
                title=track_title,
                artist=track_artist,
                album=album,
                year=year,
                track_no=track['number'],
                album_artist=album_artist,
                genre=genre,
                cover_path=cover_path
            )
            print(f"  🎧 Split: {out_path.name}")
        except Exception as e:
            print(f"  ❌ Split failed for track '{track_title}': {e}")
            success = False
            
    # Clean up original large file and CUE file after successful split
    if success:
        try:
            if full_audio_path.exists():
                full_audio_path.unlink()
            if cue_path.exists():
                cue_path.unlink()
            print(f"  🧹 Cleaned up original audio and CUE sheet.")
        except Exception as e:
            print(f"  ⚠️ Cleanup error: {e}")
    else:
        # Restore original file if split failed
        if full_audio_path.exists() and full_audio_path == temp_source_path:
            try:
                safe_rename(full_audio_path, original_audio_path)
                print(f"  ⚠️ Restored original source file due to split failures.")
            except Exception as e:
                print(f"  ⚠️ Failed to restore original source file: {e}")
            
    return success

# === Single Folder Processing ===
def process_folder(folder_path: Path):
    print(f"\n🔍 Processing directory: {folder_path.name}")
    
    # 0. Pre-repair all filenames and subdirectories recursively
    for path in sorted(folder_path.rglob("*"), key=lambda p: -len(str(p))):
        new_name = try_repair_mojibake(path.name)
        if new_name != path.name:
            new_path = path.parent / new_name
            try:
                safe_rename(path, new_path)
                print(f"  🔁 Pre-repaired: {path.name} ➡️ {new_path.name}")
            except Exception as e:
                print(f"  ⚠️ Pre-repair failed for {path.name}: {e}")
                
    # 1. Look for CUE files
    cue_files = list(folder_path.glob("*.cue"))
    cue_info = None
    cue_path = None
    
    if cue_files:
        cue_path = cue_files[0]
        content = detect_and_convert_cue(cue_path)
        cue_info = parse_cue(content)
        
        # Rewrite CUE to UTF-8-BOM
        with open(cue_path, 'w', encoding='utf-8-sig') as f:
            f.write(content)

    # 2. Determine if it's already split (even with CUE)
    audio_files = list(folder_path.glob("*.wav")) + list(folder_path.glob("*.flac")) + list(folder_path.glob("*.ape")) + list(folder_path.glob("*.dts"))
    
    is_already_split = False
    if cue_info:
        unique_files = list(set(t['file'] for t in cue_info['tracks'] if t['file']))
        if len(unique_files) > 1:
            is_already_split = True
        else:
            cue_audio_file = unique_files[0] if unique_files else cue_info.get('audio_file')
            if len(audio_files) > 1:
                largest_file = max(audio_files, key=lambda p: p.stat().st_size)
                if largest_file.stat().st_size < 120 * 1024 * 1024:
                    is_already_split = True
                else:
                    # Check if the cue specified audio file exists on disk
                    exists_on_disk = False
                    if cue_audio_file:
                        cue_audio_name_norm = normalize_for_match(cue_audio_file)
                        for af in audio_files:
                            if normalize_for_match(af.name) == cue_audio_name_norm:
                                exists_on_disk = True
                                break
                    if not exists_on_disk and cue_audio_file:
                        cue_stem_norm = normalize_for_match(Path(cue_audio_file).stem)
                        for af in audio_files:
                            if normalize_for_match(af.stem) == cue_stem_norm:
                                exists_on_disk = True
                                break
                    if not exists_on_disk:
                        is_already_split = True
    else:
        is_already_split = True

    # 3. Extract metadata
    if cue_info:
        album_artist = clean_text(cue_info['performer'])
        album = clean_album_name(clean_text(cue_info['album']))
        year = cue_info['date']
        genre = cue_info['genre']
    else:
        album_artist = ""
        album = ""
        year = ""
        genre = ""

    if not cue_info and audio_files:
        first_audio = audio_files[0]
        ext = first_audio.suffix.lower()
        m_artist = ""
        m_album = ""
        m_year = ""
        try:
            if ext == '.flac':
                audio_tags = FLAC(first_audio)
                if audio_tags:
                    artist_tag = audio_tags.get('artist')
                    albumartist_tag = audio_tags.get('albumartist')
                    m_artist = albumartist_tag[0] if albumartist_tag else artist_tag[0] if artist_tag else ""
                    album_tag = audio_tags.get('album')
                    m_album = album_tag[0] if album_tag else ""
                    date_tag = audio_tags.get('date')
                    year_tag = audio_tags.get('year')
                    m_year_raw = date_tag[0] if date_tag else year_tag[0] if year_tag else ""
                    if m_year_raw:
                        year_match = re.search(r'\b(19\d{2}|20\d{2})\b', m_year_raw)
                        if year_match:
                            m_year = year_match.group(1)
            elif ext in {'.wav', '.wave'}:
                audio_tags = WAVE(first_audio)
                if audio_tags and audio_tags.tags:
                    tpe1 = audio_tags.tags.get('TPE1')
                    tpe2 = audio_tags.tags.get('TPE2')
                    talb = audio_tags.tags.get('TALB')
                    tyer = audio_tags.tags.get('TYER')
                    tdrc = audio_tags.tags.get('TDRC')
                    
                    m_artist = str(tpe2.text[0]) if tpe2 and tpe2.text else str(tpe1.text[0]) if tpe1 and tpe1.text else ""
                    m_album = str(talb.text[0]) if talb and talb.text else ""
                    
                    m_year_raw = str(tyer.text[0]) if tyer and tyer.text else str(tdrc.text[0]) if tdrc and tdrc.text else ""
                    if m_year_raw:
                        year_match = re.search(r'\b(19\d{2}|20\d{2})\b', m_year_raw)
                        if year_match:
                            m_year = year_match.group(1)
                            
            if m_artist:
                album_artist = clean_text(m_artist)
            if m_album:
                album = clean_album_name(clean_text(m_album))
            if m_year:
                year = m_year
        except Exception:
            pass

    # Filter out junk/generic values in tags to let folder name parser override them
    if album_artist in {"[]", "{}", "Unknown Artist", "Unknown", "未知", "未知藝術家", "未知艺术家", "Various Artists", "Various"}:
        album_artist = ""
    if album in {"電影原聲帶", "原聲帶", "原聲大碟", "電影原聲大碟", "Soundtrack", "OST", "Unknown Album", "Unknown", "未知標題", "未知标题", "未知專輯", "未知专辑"}:
        album = ""

    if not album_artist or not album:
        f_artist, f_year, f_album = parse_folder_name(folder_path.name)
        album_artist = album_artist or f_artist
        album = album or clean_album_name(f_album)
        year = year or f_year

    # Check if original folder name has disc info (CD1, CD2, Disc 1, etc.) but the current album name does not have it.
    if album:
        disc_match = re.search(r'\b(CD\s*\d+|Disc\s*\d+|Disk\s*\d+|CD[一二三四五六七八九十]+|Disc[一二三四五六七八九十]+)\b', folder_path.name, re.IGNORECASE)
        if disc_match:
            disc_str = disc_match.group(1)
            # Check if disc_str is already in album (normalized comparison)
            norm_disc = re.sub(r'\s+', '', disc_str).lower()
            norm_album = re.sub(r'\s+', '', album).lower()
            if norm_disc not in norm_album:
                album = f"{album} {disc_str}"

    # 4. Rename directory first
    if year:
        new_folder_name = sanitize_folder_name(f"{album_artist} - {year} - {album}")
    else:
        new_folder_name = sanitize_folder_name(f"{album_artist} - {album}")
    new_folder_path = folder_path.parent / new_folder_name
    
    if new_folder_path != folder_path:
        if new_folder_path.exists():
            idx = 1
            while (folder_path.parent / f"{new_folder_name} ({idx})").exists():
                idx += 1
            new_folder_path = folder_path.parent / f"{new_folder_name} ({idx})"
        try:
            shutil.move(str(folder_path), str(new_folder_path))
            print(f"  📁 Renamed directory: {folder_path.name} ➡️ {new_folder_path.name}")
            folder_path = new_folder_path
            if cue_path:
                cue_path = folder_path / cue_path.name
        except Exception as e:
            print(f"  ⚠️ Directory rename failed: {e}")

    # 5. Identify, rename and clean cover/back images recursively, and delete other extra files/folders
    all_images = []
    for p in folder_path.rglob("*"):
        if p.is_file() and p.suffix.lower() in {'.jpg', '.jpeg', '.png'}:
            all_images.append(p)
            
    cover_file = None
    back_file = None
    
    if all_images:
        # Search for cover file first
        for img in all_images:
            stem_lower = img.stem.lower()
            if stem_lower in {'cover', '封面', 'front'}:
                cover_file = img
                break
        if not cover_file:
            for img in all_images:
                name_lower = img.name.lower()
                if 'cover' in name_lower or '封面' in name_lower or 'front' in name_lower:
                    cover_file = img
                    break
                    
        # Search for back file
        for img in all_images:
            stem_lower = img.stem.lower()
            if stem_lower in {'back', '封底'}:
                back_file = img
                break
        if not back_file:
            for img in all_images:
                name_lower = img.name.lower()
                if 'back' in name_lower or '封底' in name_lower or 'rear' in name_lower:
                    back_file = img
                    break
                    
        if not cover_file:
            remaining_images = [img for img in all_images if img != back_file]
            if remaining_images:
                cover_file = remaining_images[0]
    else:
        # Fetch from online APIs only if no local images exist at all
        cover_file = fetch_online_cover(album_artist, album, folder_path)
            
    final_cover_path = None
    if cover_file:
        final_cover_path = folder_path / f"cover{cover_file.suffix.lower()}"
        if cover_file.resolve() != final_cover_path.resolve() or cover_file.name != final_cover_path.name:
            try:
                safe_rename(cover_file, final_cover_path)
                print(f"  🖼️ Renamed cover: {cover_file.name} ➡️ {final_cover_path.name}")
            except Exception as e:
                print(f"  ⚠️ Failed to rename cover: {e}")
                final_cover_path = cover_file
    
    final_back_path = None
    if back_file:
        final_back_path = folder_path / f"back{back_file.suffix.lower()}"
        if back_file.resolve() != final_back_path.resolve() or back_file.name != final_back_path.name:
            try:
                safe_rename(back_file, final_back_path)
                print(f"  🖼️ Renamed back: {back_file.name} ➡️ {final_back_path.name}")
            except Exception as e:
                print(f"  ⚠️ Failed to rename back: {e}")
                final_back_path = back_file

    # Delete other images
    for img in all_images:
        if img.exists():
            is_kept = False
            for kept in [cover_file, back_file, final_cover_path, final_back_path]:
                if kept and img.resolve() == kept.resolve():
                    is_kept = True
                    break
            if not is_kept:
                try:
                    img.unlink()
                    print(f"  🧹 Deleted extra image: {img.name}")
                except Exception as e:
                    print(f"  ⚠️ Failed to delete extra image {img.name}: {e}")
                
    # Clean up non-audio, non-image, non-text files and extra subdirectories (keeping directories for manual revision)
    for item in list(folder_path.iterdir()):
        if item.is_dir():
            print(f"  📁 Kept directory for manual revision: {item.name}")
        elif item.is_file():
            suffix_lower = item.suffix.lower()
            if suffix_lower in {'.url', '.log', '.html', '.htm', '.docx', '.doc', '.xlsx', '.xls', '.pdf', '.cue', '.bak'}:
                if cue_path and item.resolve() == cue_path.resolve():
                    continue
                try:
                    item.unlink()
                    print(f"  🧹 Deleted extra file: {item.name}")
                except Exception as e:
                    print(f"  ⚠️ Failed to delete extra file {item.name}: {e}")
            elif suffix_lower == '.txt':
                if item.stem.lower() in {'專輯簡介', '專輯簡介', '专辑简介', 'intro', 'album_intro'}:
                    target_txt = folder_path / "專輯簡介.txt"
                    if item.name != target_txt.name:
                        try:
                            safe_rename(item, target_txt)
                            print(f"  📝 Renamed intro: {item.name} ➡️ 專輯簡介.txt")
                        except Exception as e:
                            print(f"  ⚠️ Failed to rename intro text file: {e}")
                else:
                    try:
                        item.unlink()
                        print(f"  🧹 Deleted extra text file: {item.name}")
                    except Exception as e:
                        print(f"  ⚠️ Failed to delete extra text file {item.name}: {e}")

    cover_path = final_cover_path

    # 6. Process tracks
    # Refresh audio file list with renamed folder path
    audio_files = list(folder_path.glob("*.wav")) + list(folder_path.glob("*.flac")) + list(folder_path.glob("*.ape")) + list(folder_path.glob("*.dts"))
    
    if not is_already_split and cue_info:
        # --- Run split path ---
        split_cue_file(cue_info, cue_path, album_artist, year, album, genre)
    else:
        # --- Already split path ---
        # Detect and delete large unsplit WAV/FLAC files if individual tracks exist
        tracks_exist = any(re.match(r'^\d+', f.stem) for f in audio_files)
        if tracks_exist:
            for f in list(audio_files):
                if not re.match(r'^\d+', f.stem) and f.stat().st_size > 100 * 1024 * 1024:
                    print(f"  🧹 Deleting large unsplit audio file: {f.name}")
                    try:
                        f.unlink()
                        audio_files.remove(f)
                    except Exception as e:
                        print(f"  ⚠️ Failed to delete large file: {e}")

        # Convert pre-split FLAC files to WAV, tag them, and move the original FLAC files to D:\Music\FLAC\{folder_name}
        flac_files = [f for f in audio_files if f.suffix.lower() == '.flac']
        if flac_files:
            target_flac_dir = Path("D:/Music/FLAC") / folder_path.name
            target_flac_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy cover images and intro text to FLAC folder if they exist
            for item in folder_path.iterdir():
                if item.is_file() and item.suffix.lower() in {'.jpg', '.jpeg', '.png', '.txt'}:
                    try:
                        shutil.copy2(item, target_flac_dir / item.name)
                        print(f"  🖼️/📝 Copied to FLAC folder: {item.name}")
                    except Exception as e:
                        print(f"  ⚠️ Failed to copy {item.name} to FLAC folder: {e}")
                        
            for audio_file in flac_files:
                stem = audio_file.stem.strip()
                track_no = ""
                title = stem
                
                m = re.match(r'^(\d+)[\s,.\-]*+(.+)$', stem)
                if m:
                    track_no = m.group(1)
                    title = m.group(2).strip()
                else:
                    fn_parts = stem.split(' - ')
                    if len(fn_parts) == 2:
                        title = fn_parts[1].strip()
                        
                track_title = clean_text(title)
                track_artist = album_artist
                
                new_wav_path = audio_file.with_suffix(".wav")
                new_flac_name = f"{track_artist} - {track_title}.flac"
                new_flac_path = target_flac_dir / new_flac_name
                
                # 1. Convert to WAV (same stem, .wav extension)
                print(f"  🔊 Converting: {audio_file.name} ➡️ {new_wav_path.name}")
                cmd = [
                    FFMPEG_PATH,
                    '-i', str(audio_file.resolve()),
                    '-acodec', 'pcm_s16le',
                    '-y', str(new_wav_path.resolve())
                ]
                try:
                    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, check=True)
                except Exception as e:
                    print(f"  ❌ WAV conversion failed for {audio_file.name}: {e}")
                    continue
                    
                # 2. Tag FLAC file
                write_audio_tags(
                    file_path=audio_file,
                    title=track_title,
                    artist=track_artist,
                    album=album,
                    year=year,
                    track_no=track_no,
                    album_artist=album_artist,
                    genre=genre,
                    cover_path=cover_path
                )
                
                # 3. Move FLAC to D:\Music\FLAC\{folder_name}\{Artist} - {Title}.flac
                try:
                    safe_rename(audio_file, new_flac_path)
                    print(f"  ➡️ Moved FLAC: {audio_file.name} ➡️ D:\\Music\\FLAC\\{folder_path.name}\\{new_flac_path.name}")
                except Exception as e:
                    print(f"  ⚠️ Failed to move FLAC {audio_file.name}: {e}")
                    
            # Refresh audio_files list for downstream tagging & renaming (now contains .wav files)
            audio_files = list(folder_path.glob("*.wav")) + list(folder_path.glob("*.flac")) + list(folder_path.glob("*.ape")) + list(folder_path.glob("*.dts"))

        # If we have CUE tracks, try to match them with audio files
        matched_tracks = False
        if cue_info and cue_info['tracks']:
            tracks = cue_info['tracks']
            # Case 1: Multi-file CUE matching by specified filename
            unique_files = list(set(t['file'] for t in tracks if t['file']))
            if len(unique_files) > 1:
                matched_tracks = True
                for track in tracks:
                    t_file_name = track['file']
                    if not t_file_name:
                        continue
                    t_norm = normalize_for_match(t_file_name)
                    target_file = None
                    for af in audio_files:
                        if normalize_for_match(af.name) == t_norm:
                            target_file = af
                            break
                    if not target_file:
                        # Try without extension match just in case
                        t_stem_norm = normalize_for_match(Path(t_file_name).stem)
                        for af in audio_files:
                            if normalize_for_match(af.stem) == t_stem_norm:
                                target_file = af
                                break
                    if target_file:
                        track_title = clean_track_title(track['title'])
                        track_artist = clean_text(track['performer']) if track['performer'] else album_artist
                        write_audio_tags(
                            file_path=target_file,
                            title=track_title,
                            artist=track_artist,
                            album=album,
                            year=year,
                            track_no=track['number'],
                            album_artist=album_artist,
                            genre=genre,
                            cover_path=cover_path
                        )
                        # Rename
                        new_filename = f"{clean_text(track_artist)} - {clean_text(track_title)}{target_file.suffix}"
                        new_file_path = folder_path / new_filename
                        if new_file_path.name != target_file.name:
                            try:
                                safe_rename(target_file, new_file_path)
                                print(f"  🔁 Renamed: {target_file.name} ➡️ {new_file_path.name}")
                            except Exception as e:
                                print(f"  ⚠️ Rename failed for {target_file.name}: {e}")
            
            # Case 2: Single-file CUE matching sorted audio files by index
            elif len(audio_files) == len(tracks):
                matched_tracks = True
                sorted_audio = sorted(audio_files, key=lambda f: f.name)
                for audio_file, track in zip(sorted_audio, tracks):
                    track_title = clean_track_title(track['title'])
                    track_artist = clean_text(track['performer']) if track['performer'] else album_artist
                    write_audio_tags(
                        file_path=audio_file,
                        title=track_title,
                        artist=track_artist,
                        album=album,
                        year=year,
                        track_no=track['number'],
                        album_artist=album_artist,
                        genre=genre,
                        cover_path=cover_path
                    )
                    new_filename = f"{clean_text(track_artist)} - {clean_text(track_title)}{audio_file.suffix}"
                    new_file_path = folder_path / new_filename
                    if new_file_path.name != audio_file.name:
                        try:
                            safe_rename(audio_file, new_file_path)
                            print(f"  🔁 Renamed: {audio_file.name} ➡️ {new_file_path.name}")
                        except Exception as e:
                            print(f"  ⚠️ Rename failed for {audio_file.name}: {e}")
                            
            # Case 3: Match by track number or title search (fallback if length doesn't match)
            if not matched_tracks:
                matched_tracks = True
                matched_files = set()
                for track in tracks:
                    track_no = track['number'].zfill(2)
                    track_title_norm = normalize_for_match(track['title'])
                    
                    target_file = None
                    # First try to match by track number at the start of filename
                    for af in audio_files:
                        if af in matched_files:
                            continue
                        af_track_no = get_track_number_from_filename(af.name)
                        if af_track_no == track_no:
                            target_file = af
                            break
                            
                    # Second try to match by title inclusion
                    if not target_file and track['title']:
                        for af in audio_files:
                            if af in matched_files:
                                continue
                            af_name_norm = normalize_for_match(af.name)
                            if track_title_norm in af_name_norm:
                                target_file = af
                                break
                                
                    if target_file:
                        matched_files.add(target_file)
                        track_title = clean_track_title(track['title'])
                        track_artist = clean_text(track['performer']) if track['performer'] else album_artist
                        write_audio_tags(
                            file_path=target_file,
                            title=track_title,
                            artist=track_artist,
                            album=album,
                            year=year,
                            track_no=track['number'],
                            album_artist=album_artist,
                            genre=genre,
                            cover_path=cover_path
                        )
                        new_filename = f"{clean_text(track_artist)} - {clean_text(track_title)}{target_file.suffix}"
                        new_file_path = folder_path / new_filename
                        if new_file_path.name != target_file.name:
                            try:
                                safe_rename(target_file, new_file_path)
                                print(f"  🔁 Renamed: {target_file.name} ➡️ {new_file_path.name}")
                            except Exception as e:
                                print(f"  ⚠️ Rename failed for {target_file.name}: {e}")

        # Fallback: filename parsing path
        if not matched_tracks:
            for audio_file in audio_files:
                stem = audio_file.stem.strip()
                track_no = ""
                track_artist = album_artist
                title = stem
                
                # Check for track number at the beginning, e.g. "01. Title" or "01 - Artist - Title"
                m = re.match(r'^(\d+)[\s,.\-]*+(.+)$', stem)
                if m:
                    track_no = m.group(1)
                    rest = m.group(2).strip()
                else:
                    rest = stem
                
                # Check if the rest has " - "
                fn_parts = rest.split(' - ')
                if len(fn_parts) == 2:
                    track_artist = fn_parts[0].strip()
                    title = fn_parts[1].strip()
                else:
                    title = rest
                        
                write_audio_tags(
                    file_path=audio_file,
                    title=title,
                    artist=track_artist,
                    album=album,
                    year=year,
                    track_no=track_no,
                    album_artist=album_artist,
                    cover_path=cover_path
                )
                
                new_filename = f"{clean_text(track_artist)} - {clean_text(title)}{audio_file.suffix}"
                new_file_path = folder_path / new_filename
                if new_file_path.name != audio_file.name:
                    try:
                        safe_rename(audio_file, new_file_path)
                        print(f"  🔁 Renamed: {audio_file.name} ➡️ {new_file_path.name}")
                    except Exception as e:
                        print(f"  ⚠️ Rename failed for {audio_file.name}: {e}")

        # Delete CUE file if it was already split
        if cue_path and cue_path.exists():
            try:
                cue_path.unlink()
                print("  🧹 Deleted CUE sheet from pre-split folder.")
            except Exception as e:
                print(f"  ⚠️ Failed to delete CUE sheet: {e}")

    # Convert all remaining file names in the folder to traditional Chinese
    for path in sorted(folder_path.rglob('*'), key=lambda p: -len(str(p))):
        if path.is_file():
            new_name = clean_text(path.name)
            if new_name != path.name:
                new_path = path.parent / new_name
                try:
                    safe_rename(path, new_path)
                    print(f"  🔁 Renamed extra file: {path.name} ➡️ {new_path.name}")
                except Exception as e:
                    print(f"  ⚠️ Failed to rename extra file {path.name}: {e}")

# === Main Pipeline ===
def extract_archives_recursively(extract_dir: Path):
    # Search for nested archives
    extensions = SUPPORTED_ARCHIVES
    found_nested = True
    while found_nested:
        found_nested = False
        for root, _, files in os.walk(extract_dir):
            for file in files:
                fpath = Path(root) / file
                if fpath.suffix.lower() in extensions or fpath.name.lower().endswith('.tar.gz'):
                    nested_temp = fpath.parent / f"_nested_temp_{fpath.stem}"
                    try:
                        nested_temp.mkdir(exist_ok=True)
                        print(f"  ⚙️ Extracting nested archive '{fpath.name}'...")
                        
                        suffix = fpath.suffix.lower()
                        is_tar_gz = fpath.name.lower().endswith('.tar.gz')
                        
                        if suffix == '.zip':
                            import zipfile
                            with zipfile.ZipFile(fpath, 'r') as zf:
                                for member in zf.infolist():
                                    decoded_name = None
                                    if member.flag_bits & 0x800:
                                        decoded_name = member.filename
                                    else:
                                        try:
                                            filename_bytes = member.filename.encode('cp437')
                                            for enc in ['utf-8', 'gb18030', 'big5', 'cp950', 'cp936', 'latin-1']:
                                                try:
                                                    decoded_name = filename_bytes.decode(enc)
                                                    break
                                                except UnicodeDecodeError:
                                                    continue
                                        except Exception:
                                            pass
                                    if not decoded_name:
                                        decoded_name = member.filename
                                    decoded_name = try_repair_mojibake(decoded_name)
                                    decoded_name = converter.convert(decoded_name)
                                    path_parts = []
                                    for part in Path(decoded_name).parts:
                                        clean_part = re.sub(r'[\\/*?:"<>|]', '', part).strip()
                                        if clean_part:
                                            path_parts.append(clean_part)
                                    if not path_parts:
                                        continue
                                    member_target = nested_temp / Path(*path_parts)
                                    if member.is_dir():
                                        member_target.mkdir(parents=True, exist_ok=True)
                                    else:
                                        member_target.parent.mkdir(parents=True, exist_ok=True)
                                        with zf.open(member) as source, open(member_target, 'wb') as target_f:
                                            shutil.copyfileobj(source, target_f)
                                            
                        elif suffix == '.tar' or is_tar_gz:
                            import tarfile
                            opened = False
                            for enc in ['utf-8', 'gb18030', 'big5', 'cp950', 'cp936', 'latin-1']:
                                try:
                                    with tarfile.open(fpath, 'r', encoding=enc) as tf:
                                        for member in tf.getmembers():
                                            decoded_name = try_repair_mojibake(member.name)
                                            decoded_name = converter.convert(decoded_name)
                                            path_parts = []
                                            for part in Path(decoded_name).parts:
                                                clean_part = re.sub(r'[\\/*?:"<>|]', '', part).strip()
                                                if clean_part:
                                                    path_parts.append(clean_part)
                                            if not path_parts:
                                                continue
                                            member.name = str(Path(*path_parts))
                                            tf.extract(member, path=nested_temp)
                                    opened = True
                                    break
                                except Exception:
                                    continue
                            if not opened:
                                with tarfile.open(fpath, 'r') as tf:
                                    tf.extractall(path=nested_temp)
                        else:
                            seven_zip = r"C:\Program Files\7-Zip\7z.exe"
                            if os.path.exists(seven_zip):
                                import subprocess
                                cmd = [seven_zip, "x", str(fpath.resolve()), f"-o{nested_temp.resolve()}", "-y"]
                                res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
                                # 7z exit codes: 0=no error, 1=warning (e.g. CRC error but files still extracted)
                                if res.returncode not in (0, 1) and not any(nested_temp.iterdir()):
                                    raise RuntimeError(f"7z failed with exit code {res.returncode}")
                            else:
                                if patoolib is None:
                                    raise RuntimeError("patoolib is not installed and 7z.exe was not found. Cannot extract .rar/.7z archives.")
                                patoolib.extract_archive(str(fpath), outdir=str(nested_temp), verbosity=-1)
                            
                        eff_dir = nested_temp
                        while True:
                            entries = list(eff_dir.iterdir())
                            if len(entries) == 1 and entries[0].is_dir():
                                eff_dir = entries[0]
                            else:
                                break
                        for item in eff_dir.iterdir():
                            dest = fpath.parent / item.name
                            if dest.exists():
                                if dest.is_dir():
                                    shutil.rmtree(dest)
                                else:
                                    dest.unlink()
                            shutil.move(str(item), str(dest))
                        
                        fpath.unlink()
                        print(f"  ✅ Extracted and deleted nested archive: {fpath.name}")
                        found_nested = True
                    except Exception as ex:
                        print(f"  ⚠️ Failed to extract nested archive '{fpath.name}': {ex}")
                    finally:
                        if nested_temp.exists():
                            shutil.rmtree(nested_temp, ignore_errors=True)
                    break
            if found_nested:
                break

def decompress_archives(root_dir: Path):
    print(f"📦 Scanning for archives in: {root_dir}")
    for file in os.listdir(root_dir):
        fpath = root_dir / file
        
        # Handle double extensions or extensions in SUPPORTED_ARCHIVES
        is_archive = False
        matched_ext = ""
        for ext in sorted(SUPPORTED_ARCHIVES, key=len, reverse=True):
            if fpath.name.lower().endswith(ext):
                is_archive = True
                matched_ext = ext
                break
                
        if fpath.is_file() and is_archive:
            target_name = fpath.name[:-len(matched_ext)]
            cleaned_target_name = clean_text(target_name)
            target = root_dir / cleaned_target_name
            
            if target.exists():
                print(f"ℹ️ Target folder '{target.name}' already exists. Skipping decompression.")
                try:
                    fpath.unlink()
                    print(f"  🧹 Deleted duplicate archive file: {fpath.name}")
                except Exception as e:
                    print(f"  ⚠️ Failed to delete duplicate archive file {fpath.name}: {e}")
                continue
                
            temp_dir = fpath.parent / "_temp_"
            decompressed_ok = False
            try:
                temp_dir.mkdir(exist_ok=True)
                print(f"⚙️ Extracting '{fpath.name}'...")
                
                suffix = fpath.suffix.lower()
                is_tar_gz = fpath.name.lower().endswith('.tar.gz')
                
                if suffix == '.zip':
                    import zipfile
                    with zipfile.ZipFile(fpath, 'r') as zf:
                        for member in zf.infolist():
                            decoded_name = None
                            if member.flag_bits & 0x800:
                                decoded_name = member.filename
                            else:
                                try:
                                    filename_bytes = member.filename.encode('cp437')
                                    for enc in ['utf-8', 'gb18030', 'big5', 'cp950', 'cp936', 'latin-1']:
                                        try:
                                            decoded_name = filename_bytes.decode(enc)
                                            break
                                        except UnicodeDecodeError:
                                            continue
                                except Exception:
                                    pass
                            if not decoded_name:
                                decoded_name = member.filename
                            decoded_name = try_repair_mojibake(decoded_name)
                            decoded_name = converter.convert(decoded_name)
                            path_parts = []
                            for part in Path(decoded_name).parts:
                                clean_part = re.sub(r'[\\/*?:"<>|]', '', part).strip()
                                if clean_part:
                                    path_parts.append(clean_part)
                            if not path_parts:
                                continue
                            member_target = temp_dir / Path(*path_parts)
                            if member.is_dir():
                                member_target.mkdir(parents=True, exist_ok=True)
                            else:
                                member_target.parent.mkdir(parents=True, exist_ok=True)
                                with zf.open(member) as source, open(member_target, 'wb') as target_f:
                                    shutil.copyfileobj(source, target_f)
                    decompressed_ok = True
                    
                elif suffix == '.tar' or is_tar_gz:
                    import tarfile
                    opened = False
                    for enc in ['utf-8', 'gb18030', 'big5', 'cp950', 'cp936', 'latin-1']:
                        try:
                            with tarfile.open(fpath, 'r', encoding=enc) as tf:
                                for member in tf.getmembers():
                                    decoded_name = try_repair_mojibake(member.name)
                                    decoded_name = converter.convert(decoded_name)
                                    path_parts = []
                                    for part in Path(decoded_name).parts:
                                        clean_part = re.sub(r'[\\/*?:"<>|]', '', part).strip()
                                        if clean_part:
                                            path_parts.append(clean_part)
                                    if not path_parts:
                                        continue
                                    member.name = str(Path(*path_parts))
                                    tf.extract(member, path=temp_dir)
                            opened = True
                            break
                        except Exception:
                            continue
                    if not opened:
                        with tarfile.open(fpath, 'r') as tf:
                            tf.extractall(path=temp_dir)
                    decompressed_ok = True
                else:
                    seven_zip = r"C:\Program Files\7-Zip\7z.exe"
                    if os.path.exists(seven_zip):
                        import subprocess
                        cmd = [seven_zip, "x", str(fpath.resolve()), f"-o{temp_dir.resolve()}", "-y"]
                        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
                        # 7z exit codes: 0=no error, 1=warning (e.g. CRC error but files still extracted)
                        if res.returncode in (0, 1) or any(temp_dir.iterdir()):
                            decompressed_ok = True
                            if res.returncode not in (0, 1):
                                print(f"  ⚠️ 7-Zip returned warning/error code {res.returncode}, but files were extracted. Proceeding...")
                        else:
                            raise RuntimeError(f"7z failed with exit code {res.returncode}")
                    else:
                        if patoolib is None:
                            raise RuntimeError("patoolib is not installed and 7z.exe was not found. Cannot extract .rar/.7z archives.")
                        patoolib.extract_archive(str(fpath), outdir=str(temp_dir), verbosity=-1)
                        decompressed_ok = True
                
                if decompressed_ok:
                    extract_archives_recursively(temp_dir)
                    effective_dir = temp_dir
                    while True:
                        entries = list(effective_dir.iterdir())
                        if len(entries) == 1 and entries[0].is_dir():
                            effective_dir = entries[0]
                        else:
                            break
                    if target.exists():
                        shutil.rmtree(target)
                    shutil.move(str(effective_dir), str(target))
                    print(f"✅ Decompressed: {fpath.name}")
                    try:
                        fpath.unlink()
                        print(f"  🧹 Deleted archive file: {fpath.name}")
                    except Exception as e:
                        print(f"  ⚠️ Failed to delete archive file {fpath.name}: {e}")
            except Exception as e:
                print(f"❌ Decompression failed for '{fpath.name}': {e}")
            finally:
                if temp_dir.exists():
                    shutil.rmtree(temp_dir, ignore_errors=True)

def group_root_level_files(work_dir: Path):
    root_files = [work_dir / f for f in os.listdir(work_dir) if (work_dir / f).is_file()]
    audio_extensions = {'.wav', '.wave', '.flac', '.ape', '.dts'}
    has_audio = any(p.suffix.lower() in audio_extensions for p in root_files)
    has_cue = any(p.suffix.lower() == '.cue' for p in root_files)
    
    if not (has_audio or has_cue):
        return
        
    print(f"📁 Found root-level audio/CUE files directly in: {work_dir}. Grouping them...")
    
    album_artist = ""
    album = ""
    year = ""
    
    cue_files = [p for p in root_files if p.suffix.lower() == '.cue']
    if cue_files:
        try:
            cue_path = cue_files[0]
            content = detect_and_convert_cue(cue_path)
            cue_info = parse_cue(content)
            if cue_info:
                album_artist = clean_text(cue_info.get('performer', ''))
                album = clean_album_name(clean_text(cue_info.get('album', '')))
                year = cue_info.get('date', '')
                if year:
                    year_match = re.search(r'\b(19\d{2}|20\d{2})\b', str(year))
                    year = year_match.group(1) if year_match else ""
        except Exception as e:
            print(f"  ⚠️ Error parsing root CUE metadata: {e}")
            
    if not album_artist or not album:
        audio_files = [p for p in root_files if p.suffix.lower() in audio_extensions]
        if audio_files:
            try:
                first_audio = audio_files[0]
                ext = first_audio.suffix.lower()
                m_artist = ""
                m_album = ""
                m_year = ""
                if ext == '.flac':
                    audio_tags = FLAC(first_audio)
                    if audio_tags:
                        artist_tag = audio_tags.get('artist')
                        albumartist_tag = audio_tags.get('albumartist')
                        m_artist = albumartist_tag[0] if albumartist_tag else artist_tag[0] if artist_tag else ""
                        album_tag = audio_tags.get('album')
                        m_album = album_tag[0] if album_tag else ""
                        date_tag = audio_tags.get('date')
                        year_tag = audio_tags.get('year')
                        m_year_raw = date_tag[0] if date_tag else year_tag[0] if year_tag else ""
                        if m_year_raw:
                            year_match = re.search(r'\b(19\d{2}|20\d{2})\b', m_year_raw)
                            if year_match:
                                m_year = year_match.group(1)
                elif ext in {'.wav', '.wave'}:
                    audio_tags = WAVE(first_audio)
                    if audio_tags and audio_tags.tags:
                        tpe1 = audio_tags.tags.get('TPE1')
                        tpe2 = audio_tags.tags.get('TPE2')
                        talb = audio_tags.tags.get('TALB')
                        tyer = audio_tags.tags.get('TYER')
                        tdrc = audio_tags.tags.get('TDRC')
                        m_artist = str(tpe2.text[0]) if tpe2 and tpe2.text else str(tpe1.text[0]) if tpe1 and tpe1.text else ""
                        m_album = str(talb.text[0]) if talb and talb.text else ""
                        m_year_raw = str(tyer.text[0]) if tyer and tyer.text else str(tdrc.text[0]) if tdrc and tdrc.text else ""
                        if m_year_raw:
                            year_match = re.search(r'\b(19\d{2}|20\d{2})\b', m_year_raw)
                            if year_match:
                                m_year = year_match.group(1)
                if m_artist:
                    album_artist = clean_text(m_artist)
                if m_album:
                    album = clean_album_name(clean_text(m_album))
                if m_year:
                    year = m_year
            except Exception as e:
                print(f"  ⚠️ Error parsing root audio metadata: {e}")
                
    if album_artist in {"", "[]", "{}", "Unknown Artist", "Unknown", "未知", "未知藝術家", "未知艺术家", "Various Artists", "Various"}:
        album_artist = "Unknown Artist"
    if album in {"", "電影原聲帶", "原聲帶", "原聲大碟", "電影原聲大碟", "Soundtrack", "OST", "Unknown Album", "Unknown", "未知標題", "未知标题", "未知專輯", "未知专辑"}:
        album = "Unknown Album"
        
    if year:
        new_folder_name = sanitize_folder_name(f"{album_artist} - {year} - {album}")
    else:
        new_folder_name = sanitize_folder_name(f"{album_artist} - {album}")
        
    target_dir = work_dir / new_folder_name
    if target_dir.exists():
        idx = 1
        while (work_dir / f"{new_folder_name} ({idx})").exists():
            idx += 1
        target_dir = work_dir / f"{new_folder_name} ({idx})"
        
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        for fpath in root_files:
            if fpath.name.lower() in {'desktop.ini', 'thumbs.db'} or fpath.name.startswith('.'):
                continue
            shutil.move(str(fpath), str(target_dir / fpath.name))
        print(f"✅ Root-level files grouped successfully into: {target_dir.name}")
    except Exception as e:
        print(f"❌ Failed to group root-level files: {e}")

def run_pipeline(work_dir: Path):
    if not work_dir.is_dir():
        print(f"❌ Invalid directory: {work_dir}")
        return
        
    decompress_archives(work_dir)
    group_root_level_files(work_dir)
    
    # Process all subdirectories directly under work_dir
    # We do sorted list and copy to avoid directory mutation issues during walk/rename
    subdirs = sorted([work_dir / d for d in os.listdir(work_dir) if (work_dir / d).is_dir()])
    for subdir in subdirs:
        # Ignore temp directories
        if subdir.name.startswith("_temp_"):
            continue
        try:
            process_folder(subdir)
        except Exception as e:
            print(f"❌ Error processing folder {subdir.name}: {e}")

if __name__ == "__main__":
    # Default work directory or passed from command line
    work_directory = Path(r"D:\Music\Working\WIP")
    if len(sys.argv) > 1:
        work_directory = Path(sys.argv[1])
        
    print(f"🚀 Universal Audio pipeline started. Target: {work_directory}")
    run_pipeline(work_directory)
    print("\n🎉 Pipeline complete.")

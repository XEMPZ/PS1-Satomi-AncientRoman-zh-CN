from resolve_text import *
def missing(x):
    t=x['resolved']
    return t in ('水手。','对白。','问候') or re.search('[ぁ-んァ-ヴ]',t) or (x['file']=='S002.DAT' and '内容' in t)
def todo2():
    table=resolved()
    good={key(x):x for ss in table.values() for x in ss if not missing(x)}
    extra={}
    need={}
    for d,ss in table.items():
        for x in ss:
            t=x['resolved']
            if missing(x):
                if key(x) in good:
                    t=good[key(x)]['resolved']
                else:need[jp(x)]=t
            if speaker(jp(x)) in names and speaker(t) and speaker(jp(x)) not in ('男','女','おやじ'):
                t=names[speaker(jp(x))]+'：'+t.split('：',1)[-1]
            t=t.replace('。.','。').replace('米西莉亚','米希莉亚').replace('萨琳娜','萨丽娜')
            if t!=x['resolved']:extra[ref(d,x)]=[jp(x),t]
    return need,extra
if __name__=='__main__':
    need,extra=todo2()
    print(len(extra),len(need))
    for i,(j,t) in enumerate(need.items()):print(i,j,t[:6])

    if not P('edits/extra.json').exists():
        manual='凯：啊，是戒指。|获得了白金戒指。|成为一名威风凛凛的战士！|凯：（伯克！）|女：前些天有人送来一个奇怪的老爷爷。|眼下还是先招募水手吧。|圣者：干得漂亮。|试炼将在「试炼之岛」进行。|圣者：试炼之岛上的考验极其严酷，常人难以承受。|士兵：他们请您立刻赶回海因罗格城。|想知道详情，就从不归港前往隐者之乡吧。|晚上在酒馆见。可别忘了啊。|我不小心把心爱的斧头掉进了湖里，结果啊，|湖里冒出一位女子，问我：“你掉的是这把斧头吗？”|她说：“你真是个诚实的人。”然后留给我另一把斧头。|那斧头很气派，可我用着总觉得不顺手。|斯巴诺夫：啊，天气真好。|今天也要打起精神干活！|雷永：你们特地跑到这种地方来干什么？|啊，什么都不用说。我也没兴趣听。|他已经去找木材了。|凯：武器倒是找到了，可好像得让神力寄宿在身上，|凯：当然，在打倒吉泽菲尔之前，我们|凯：对了，圣者大人，怎么没看见大臣？'.split('|')
        assert len(need)==len(manual)
        fixes=dict(zip(need,manual))
        for d,ss in resolved().items():
            for x in ss:
                if jp(x) in fixes and missing(x):extra[ref(d,x)]=[jp(x),fixes[jp(x)]]
        dump(P('edits/extra.json'),extra)

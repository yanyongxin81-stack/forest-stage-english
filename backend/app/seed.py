from .main import *

WORDS=[
("ecosystem","/ˈiːkəʊsɪstəm/","n.","生态系统","A forest is a complex ecosystem.","森林是一个复杂的生态系统。"),("biodiversity","/ˌbaɪəʊdaɪˈvɜːsəti/","n.","生物多样性","Biodiversity keeps forests healthy.","生物多样性使森林保持健康。"),("species","/ˈspiːʃiːz/","n.","物种","This species needs clean water.","这个物种需要清洁的水。"),("wildlife","/ˈwaɪldlaɪf/","n.","野生生物","We should protect local wildlife.","我们应该保护当地野生生物。"),("habitat","/ˈhæbɪtæt/","n.","栖息地","The wetland is their habitat.","湿地是它们的栖息地。"),("survive","/səˈvaɪv/","v.","生存","Few plants survive the drought.","很少有植物能熬过干旱。"),("disappear","/ˌdɪsəˈpɪə/","v.","消失","The birds began to disappear.","鸟儿开始消失。"),("extinction","/ɪkˈstɪŋkʃn/","n.","灭绝","The animal faces extinction.","这种动物面临灭绝。"),("carbon","/ˈkɑːbən/","n.","碳","Trees store carbon.","树木储存碳。"),("oxygen","/ˈɒksɪdʒən/","n.","氧气","Plants release oxygen.","植物释放氧气。"),("climate","/ˈklaɪmət/","n.","气候","Climate affects every habitat.","气候影响每处栖息地。"),("drought","/draʊt/","n.","干旱","The drought damaged the forest.","干旱破坏了森林。"),("agriculture","/ˈæɡrɪkʌltʃə/","n.","农业","Smart agriculture saves water.","智慧农业节约用水。"),("impact","/ˈɪmpækt/","n./v.","影响","Plastic has an impact on wildlife.","塑料对野生生物有影响。"),("damage","/ˈdæmɪdʒ/","n./v.","损害；破坏","Fires damage animal homes.","火灾破坏动物的家园。"),("recycle","/ˌriːˈsaɪkl/","v.","回收利用","We recycle paper at school.","我们在学校回收纸张。"),("policy","/ˈpɒləsi/","n.","政策","The new policy protects forests.","新政策保护森林。"),("strategy","/ˈstrætədʒi/","n.","策略","Our strategy has three steps.","我们的策略有三个步骤。"),("conservation","/ˌkɒnsəˈveɪʃn/","n.","保护；保护工作","Conservation needs everyone.","保护工作需要每个人。")]
STORY=[
("narrator","Tonight, the Forest Stage is strangely silent.","今晚，森林舞台异常安静。"),("character_a","The fireflies have disappeared! This ecosystem feels different.","萤火虫消失了！这个生态系统不太对劲。"),("character_b","Let us investigate the biodiversity around the stage.","让我们调查舞台周围的生物多样性。"),("character_c","Every species leaves a clue. Listen to the wildlife.","每个物种都会留下线索。听听野生生物的声音。"),("character_a","Their habitat is dry. Can they survive here?","它们的栖息地干涸了。它们能在这里生存吗？"),("narrator","More birds disappear, and one rare species may face extinction.","更多鸟儿消失了，一个稀有物种可能面临灭绝。"),("character_b","Trees store carbon and release oxygen.","树木储存碳并释放氧气。"),("character_c","But the changing climate has brought a long drought.","但气候变化带来了长期干旱。"),("character_a","Nearby agriculture is also using too much water.","附近的农业也使用了过多的水。"),("character_b","We must measure its impact before we act.","行动前，我们必须衡量它的影响。"),("narrator","Waste and dry soil damage the forest floor.","废弃物和干燥土壤破坏了森林地表。"),("character_c","First, we can recycle materials from the old stage.","首先，我们可以回收旧舞台的材料。"),("character_a","Next, let us propose a water-saving policy!","接下来，让我们提出节水政策！"),("character_b","Our strategy will restore habitats and protect wildlife.","我们的策略将恢复栖息地并保护野生生物。"),("character_c","Conservation turns our small actions into a new song.","保护工作让我们的小行动变成新的乐章。"),("narrator","The forest lights return. Chapter complete!","森林的灯光重新亮起。本章完成！")]

def run():
 Base.metadata.create_all(engine);s=SessionLocal()
 if not s.query(User).first():s.add_all([User(username="student",password_hash=pwd.hash("student123"),role="student"),User(username="teacher",password_hash=pwd.hash("teacher123"),role="teacher")])
 if not s.query(Vocabulary).first():
  for w,p,pos,m,e,t in WORDS:s.add(Vocabulary(word=w,phonetic=p,part_of_speech=pos,meaning_zh=m,example=e,translation=t,unit="Unit 1",difficulty=2,tags="ecology"))
  s.flush()
 if not s.query(StoryNode).first():
  for i,(sp,en,zh) in enumerate(STORY,1):s.add(StoryNode(sequence=i,speaker=sp,text_en=en,text_zh=zh,voice_id=sp,speech_rate={"character_a":1.1,"character_c":.9}.get(sp,1),auto_play=False))
  s.flush()
  nodes=s.query(StoryNode).order_by(StoryNode.sequence).all()
  for i,n in enumerate(nodes[:-1]):
   labels=["继续调查","记录这个线索"] if i%3==1 else ["继续前进"]
   for label in labels:s.add(StoryChoice(node_id=n.id,text=label,next_node_id=i+2))
 if not s.query(Exercise).first():
  vs=s.query(Vocabulary).all()
  for i,v in enumerate(vs):
   opts=[v.meaning_zh,vs[(i+1)%len(vs)].meaning_zh,vs[(i+2)%len(vs)].meaning_zh,vs[(i+3)%len(vs)].meaning_zh]
   s.add(Exercise(type="en_zh",prompt=f"{v.word} 的中文意思是？",options=json.dumps(opts,ensure_ascii=False),answer=v.meaning_zh,explanation=f"{v.word} 表示“{v.meaning_zh}”。",vocabulary_id=v.id))
  for i,v in enumerate(vs[:6]):s.add(Exercise(type="context",prompt=f"Choose: {v.example.replace(v.word, '____')}",options=json.dumps([v.word,vs[(i+1)%len(vs)].word,vs[(i+2)%len(vs)].word]),answer=v.word,explanation=f"根据句意应填 {v.word}。",vocabulary_id=v.id))
  for v in vs[6:12]:s.add(Exercise(type="spelling",prompt=f"根据中文拼写：{v.meaning_zh}",options="[]",answer=v.word,explanation=f"正确拼写是 {v.word}。",vocabulary_id=v.id))
 s.commit();s.close();print("Seed complete: 2 users, 19 words, 16 nodes, 31 exercises")
if __name__=="__main__":run()

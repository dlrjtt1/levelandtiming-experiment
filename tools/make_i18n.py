"""Writes web/i18n/{ko,ja,en}.json. Source of the participant texts: project doc 2026-11-24_pilot2_site_text.
Each entry is (ko, ja, en). Run: python tools/make_i18n.py"""
import json, os
T = {
 "title": ("청취 실험", "聴取実験", "Listening experiment"),
 "next": ("다음", "次へ", "Next"), "back": ("이전", "戻る", "Back"), "start": ("시작", "開始", "Start"), "play": ("재생", "再生", "Play"), "stop": ("정지", "停止", "Stop"), "replay": ("다시 듣기", "もう一度聞く", "Listen again"),
 "loading": ("소리를 불러오는 중입니다…", "音を読み込んでいます…", "Loading sounds…"),
 "loadError": ("소리를 불러오지 못했습니다. 인터넷 연결을 확인한 뒤 다시 시도해 주십시오.", "音を読み込めませんでした。インターネット接続を確認して、もう一度お試しください。", "The sounds could not be loaded. Please check your connection and try again."),
 "retry": ("다시 시도", "再試行", "Try again"),
 "resend": ("결과 다시 보내기", "結果を再送信", "Send the results again"),
 "otherTab": ("이 세션은 다른 탭(창)에서 이어서 진행되고 있습니다. 이 탭은 닫아 주세요.", "このセッションは別のタブ（ウィンドウ）で続行されています。このタブは閉じてください。", "This session is being continued in another tab or window. Please close this one."),
 "resumeQ": ("진행 중이던 실험이 있습니다. 이어서 하시겠습니까?", "途中まで進めた実験があります。続きから再開しますか。", "An unfinished session was found. Continue where you left off?"),
 "resumeYes": ("이어서 하기", "続きから", "Continue"), "resumeNo": ("처음부터", "最初から", "Start over"),
 "seatL": ("왼쪽", "左", "left"), "seatC": ("가운데", "中央", "centre"), "seatR": ("오른쪽", "右", "right"),
 "stage": ("무대", "舞台", "Stage"), "singer": ("가수", "歌手", "Singer"), "you": ("내 자리", "自分の席", "Your seat"), "speaker": ("스피커", "スピーカー", "Loudspeaker"),

 "introH": ("실험 안내", "実験について", "About this experiment"),
 "intro": ("<p>이 실험에서는 콘서트홀 객석에 앉아 공연을 듣는 상황을 헤드폰으로 재현합니다. 무대 위에서 소프라노가 오케스트라와 함께 노래하고, 소프라노의 목소리는 무대 양옆 스피커(PA)로 보강됩니다.</p><p>여러분은 객석의 세 자리(왼쪽·가운데·오른쪽)에 차례로 앉아, 소프라노의 노래가 어떻게 들리는지 평가합니다.</p><p>소요 시간은 약 30분이며, 중간에 휴식이 있습니다.</p>",
           "<p>この実験では、コンサートホールの客席に座って公演を聴く状況をヘッドホンで再現します。舞台上ではソプラノ歌手がオーケストラと共に歌い、ソプラノの声は舞台の両脇のスピーカー（PA）で補強されています。</p><p>参加者の皆さまには、客席の3つの席（左・中央・右）に順番に座った状態で、ソプラノの歌声がどのように聞こえるかを評価していただきます。</p><p>所要時間は約30分で、途中に休憩があります。</p>",
           "<p>In this experiment, headphones recreate listening to a performance from a seat in a concert hall. On stage, a soprano sings with an orchestra, and the soprano's voice is reinforced through loudspeakers (PA) on both sides of the stage.</p><p>You will sit in three seats in the audience (left, centre, right) in turn and rate how the soprano's singing sounds.</p><p>The experiment takes about 30 minutes, with breaks.</p>"),
 "consent": ("<p><b>참여 동의</b></p><ul>"
             "<li><b>연구 명칭:</b> 콘서트홀 확성 조건에서 직접음과 PA 보강음의 시간차와 레벨비가 정위감에 미치는 영향</li><li><b>내용:</b> 본 평가 전에 음량 맞추기와 짧은 연습이 있습니다. 소리마다 노랫소리가 가수 위치에서 들리는지, 목소리 음색의 자연스러움, 음상의 안정성을 5단계로 평가합니다. 일부 소리는 반복해서 제시됩니다. 마지막에 간단한 질문에도 답해 주십시오.</li>"
             "<li><b>참여는 자유입니다.</b> 참여하지 않거나 도중에 그만두어도 불이익은 없습니다. 도쿄예술대학 학생의 성적 등에도 영향을 주지 않습니다.</li>"
             "<li><b>참여할 수 있는 분:</b> 만 18세 이상으로, 대학·대학원·전문학교 등에서 음악 또는 음향을 전공하고 있거나 전공한 분 가운데 청력에 자각하는 이상이 없는 분. 이 실험에는 한 사람이 한 번만 참여할 수 있습니다.</li>"
             "<li><b>부담과 배려:</b> 오래 들으면 피로할 수 있습니다. 음량은 처음에 작게 시작해 조금씩 올리며, 직접 '충분히 크지만 불편하지 않은' 크기로 맞춥니다. 불편하면 바로 그만두십시오. 만일 이 실험으로 인해 건강상의 문제가 생긴 경우에는 가능한 한 대응하겠습니다.</li>"
             "<li><b>기록하는 정보:</b> 평가 응답, 재생 횟수, 듣는 데 걸린 시간과 응답까지 걸린 시간, 헤드폰 기종, 음량 설정값, 표시 언어, 브라우저 종류와 화면 크기, 좌우 확인 오류 횟수와 이해 확인 시도 횟수, 마지막 질문의 응답(청력 이상의 자각 여부, 음악·음향 경력 연수 포함). 이름·연락처·IP 주소는 기록하지 않으며, 응답은 무작위 참가자 코드로만 관리합니다.</li>"
             "<li><b>데이터 취급:</b> 응답은 실시자가 관리하는 클라우드 표(Google 스프레드시트)에 저장되며 이 연구 목적으로만 사용합니다. 학교 규정에 따라 10년간 보관한 뒤 삭제합니다. 대면으로 참여한 분의 동의서(이름)는 응답 데이터와 분리하여 보관합니다.</li>"
             "<li><b>결과 공표:</b> 학회 발표나 논문에 통계 처리한 형태로만 싣습니다. 개인이 특정되지 않습니다.</li>"
             "<li><b>동의 철회:</b> 참여 후에도 {deadline}까지 철회할 수 있습니다. 종료 화면에 나오는 참가자 코드를 적어 두었다가 아래 연락처로 알려 주십시오. 코드가 없으면 어떤 응답인지 찾을 수 없습니다.</li>"
             "<li><b>사례:</b> 대면으로 참여한 분께는 과자 등을 드립니다. 온라인으로 참여한 분도 참여 후 연락해 주시면 과자 등을 드립니다. 이때 참가자 코드는 묻지 않습니다.</li>"
             "</ul>"
             "<p><b>문의처</b><br>{experimenter}<br>(지도교원: {pi})</p>",
             "<p><b>参加への同意</b></p><ul>"
             "<li><b>研究の名称：</b>コンサートホールの拡声条件における直接音とPA補強音の時間差とレベル比が定位感に及ぼす影響</li><li><b>内容：</b>本番の評価の前に、音量合わせと短い練習があります。音ごとに、歌声が歌手の位置から聞こえるかどうか、声の音色の自然さ、音像の安定性を5段階で評価していただきます。一部の音は繰り返し提示されます。最後に、簡単な質問にもお答えください。</li>"
             "<li><b>参加は自由です。</b>参加しなくても、途中でやめても、不利益を受けることは一切ありません。本学の学生の方の場合も、成績等には一切影響しません。</li>"
             "<li><b>参加できる方：</b>18歳以上で、大学・大学院・専門学校等で音楽または音響を専攻している方、または専攻したことのある方のうち、聴覚に自覚的な異常のない方。この実験への参加はお一人1回までです。</li>"
             "<li><b>負担と配慮：</b>長時間の聴取により、疲れを感じることがあります。音量は最初は小さめにして少しずつ上げ、ご自身で「十分に大きく、かつ不快ではない」大きさに合わせてください。不快に感じたら、すぐに中止してください。万一この実験に起因した健康障害が発生した場合には、可能な限りの対応をいたします。</li>"
             "<li><b>記録する情報：</b>評価の回答、再生回数、聴取にかかった時間と回答までの時間、ヘッドホンの機種、音量の設定値、表示言語、ブラウザーの種類と画面サイズ、左右確認の誤り回数と理解確認の試行回数、最後の質問への回答（聴覚の自覚的な異常の有無、音楽・音響の経験年数を含む）。氏名・連絡先・IPアドレスは記録しません。回答は、無作為に割り当てた参加者コードで管理します。</li>"
             "<li><b>データの扱い：</b>回答は実施者が管理するクラウド上の表（Googleスプレッドシート）に保存し、本研究の目的以外には使用しません。本学の規則に従い10年間保管したのち削除します。対面で参加された方の同意書（氏名）は、回答データとは分けて保管します。</li>"
             "<li><b>結果の公表：</b>学会発表や論文において、統計処理した形でのみ公表します。個人が特定されることはありません。</li>"
             "<li><b>同意の撤回：</b>参加後も、{deadline}までは同意を撤回できます。終了画面に表示される参加者コードを控え、下記の連絡先にお知らせください。コードがない場合はご本人の回答を特定できないため、撤回の手続きができません。</li>"
             "<li><b>謝礼：</b>対面で参加された方には、謝礼として菓子等をお渡しします。オンラインで参加された方も、参加後にご連絡いただければ、同じく菓子等をお渡しします。その際、参加者コードはお聞きしません。</li>"
             "</ul>"
             "<p><b>問い合わせ先</b><br>{experimenter}<br>（指導教員：{pi}）</p>",
             "<p><b>Consent</b></p><ul>"
             "<li><b>Study title:</b> Effects of the time difference and level ratio between direct sound and PA reinforcement on localization in concert-hall sound reinforcement</li><li><b>What you will do:</b> Before the main part, you set the volume and do a short practice. For each sound, you rate whether the singing voice seems to come from the singer's position, the naturalness of its timbre, and the stability of the sound image on a 5-point scale. Some sounds are presented more than once. At the end, please answer a few short questions.</li>"
             "<li><b>Taking part is voluntary.</b> Not taking part, or stopping part-way, has no disadvantage for you, and does not affect the grades of Tokyo University of the Arts students.</li>"
             "<li><b>Who can take part:</b> people aged 18 or over who study or have studied music or audio at a university, graduate school or vocational school, and who have no known hearing problem. Each person may take part only once.</li>"
             "<li><b>Burden and care:</b> long listening can be tiring. At the start you raise the volume gradually from low and set it yourself to a level that is clearly loud but not uncomfortable. Stop at once if anything feels uncomfortable. If any health problem arises from this experiment, we will respond as far as we can.</li>"
             "<li><b>What is recorded:</b> your ratings, number of plays, listening and response times, headphone model, volume setting, display language, browser type and screen size, number of errors in the left/right check and attempts at the comprehension check, and your answers to the final questions (including whether you notice any hearing problem and your years of experience in music or audio). Your name, contact details and IP address are not recorded; answers are kept under a random participant code.</li>"
             "<li><b>Data handling:</b> answers are stored in a cloud table (Google Sheets) managed by the experimenter and used for this research only. They are kept for 10 years under university rules and then deleted. For in-person participants, the signed consent form (with your name) is kept separately from your answers.</li>"
             "<li><b>Publication:</b> results appear in presentations and papers in statistical form only. You cannot be identified.</li>"
             "<li><b>Withdrawing consent:</b> you can withdraw until {deadline}. Note the participant code shown on the last screen and send it to the contact below. Without the code your answers cannot be found.</li>"
             "<li><b>Thanks:</b> people who take part in person receive snacks or similar. If you take part online, contact the researcher afterwards and you will receive the same. You will not be asked for your participant code.</li>"
             "</ul>"
             "<p><b>Contact</b><br>{experimenter}<br>(Supervisor: {pi})</p>"),
 "consentAge": ("만 18세 이상이며, 위의 '참여할 수 있는 분' 조건을 충족합니다.", "18歳以上で、上記の「参加できる方」の条件を満たしています。", "I am 18 or older and meet the conditions under \"Who can take part\" above."),
 "consentCheck": ("위 내용을 읽고 이해했으며, 이 연구에 참여하는 데 동의합니다.", "上記の説明を読み、理解したうえで、本研究に参加することに同意します。", "I have read and understood the above, and I agree to take part in this study."),
 "credits": ("홀 모델·홀 사진: BRAS (Aspöck et al., 2020, CC BY-SA 4.0), 측면 하부·객석·무대 위 인물은 재구성. 음악: Aalto 무향 녹음 (Pätynen, Pulkki & Lokki, 2008). 인물: MetaHuman (Epic Games).",
             "ホールモデル・ホール写真：BRAS（Aspöck et al., 2020, CC BY-SA 4.0）。側面下部・客席・舞台上の人物は再構成。音楽：Aalto無響録音（Pätynen, Pulkki & Lokki, 2008）。人物：MetaHuman（Epic Games）。",
             "Hall model and photograph: BRAS (Aspöck et al., 2020, CC BY-SA 4.0); lower side walls, seats and performers reconstructed. Music: Aalto anechoic recordings (Pätynen, Pulkki & Lokki, 2008). Characters: MetaHuman (Epic Games)."),
 "pid": ("참가자 코드", "参加者コード", "Participant code"),

 "rulesH": ("지켜 주실 것", "お守りいただきたいこと", "Rules for taking part"),
 "rules": ("<p>모든 참가자가 같은 방식으로 참여하도록, 아래 내용을 끝까지 지켜 주십시오.</p><ol>"
           "<li>조용한 곳에서 <b>혼자</b> 참여하십시오. 다른 사람과 상의하지 마십시오.</li>"
           "<li><b>유선 헤드폰</b>을 쓰고, 소리를 듣고 평가하는 동안에는 벗지 마십시오. 벗을 수 있는 것은 자리와 자리 사이의 휴식 화면에서뿐입니다. 다시 쓸 때는 좌우를 확인하십시오.</li>"
           "<li>음량은 '음량 맞추기' 화면에서 한 번만 맞추고, 그 뒤에는 <b>바꾸지 마십시오.</b></li>"
           "<li>휴대폰과 컴퓨터의 알림, 소리가 나는 다른 프로그램을 모두 끄십시오.</li>"
           "<li>약 30분 동안 <b>중간에 멈추지 말고 한 번에</b> 끝내십시오. 쉴 수 있는 것은 자리와 자리 사이의 휴식 화면에서뿐이며, 휴식은 1분 정도입니다.</li>"
           "<li>질문 1은 <b>방향</b>, 질문 2는 <b>음색</b>(소리의 크기는 넣지 않음), 질문 3은 <b>한 점에 모였는지</b>를 판단합니다. 자세한 설명은 뒤에 나옵니다.</li></ol>",
           "<p>すべての参加者が同じ方法で参加できるよう、以下の内容を最後までお守りください。</p><ol>"
           "<li>静かな場所で、<b>一人で</b>参加してください。他の人と相談しないでください。</li>"
           "<li><b>有線のヘッドホン</b>を使用し、音を聞いて評価している間は外さないでください。外してよいのは、席と席の間の休憩画面だけです。付け直すときは左右を確認してください。</li>"
           "<li>音量は「音量の調整」の画面で一度だけ調整し、その後は<b>変えないでください。</b></li>"
           "<li>スマートフォンとコンピューターの通知、および音の出るほかのアプリはすべてオフにしてください。</li>"
           "<li>約30分間、<b>途中で中断せず、一度で</b>最後まで行ってください。休憩できるのは席と席の間の休憩画面だけで、休憩は1分程度です。</li>"
           "<li>質問1は<b>方向</b>、質問2は<b>音色</b>（音の大きさは含めません）、質問3は<b>一点にまとまっていたか</b>を判断します。詳しい説明はこのあとにあります。</li></ol>",
           "<p>So that everyone takes part in the same way, please keep to the following until the end.</p><ol>"
           "<li>Take part <b>alone</b>, in a quiet place. Do not discuss your answers with anyone.</li>"
           "<li>Use <b>wired headphones</b> and keep them on while you listen and rate. You may take them off only on the break screens between seats; check left and right when you put them back on.</li>"
           "<li>Set the volume once, on the volume screen, and <b>do not change it</b> afterwards.</li>"
           "<li>Turn off notifications on your phone and computer, and close any other program that makes sound.</li>"
           "<li>Do the whole session (about 30 minutes) <b>in one go, without stopping</b>. You can rest only on the break screens between seats, for about one minute.</li>"
           "<li>Question 1 is about <b>direction</b>, Question 2 about <b>timbre</b> (not loudness), and Question 3 about <b>whether the sound was gathered at one point</b>. The details follow later.</li></ol>"),
 "rulesCheck": ("위 내용을 모두 읽었으며, 그대로 지키겠습니다.", "上記の内容をすべて読み、そのとおりに守ります。", "I have read all of the above and will keep to it."),
 "hpH": ("헤드폰 안내", "ヘッドホンについて", "Headphones"),
 "hp": ("<ul><li><b>유선 헤드폰만</b> 사용해 주십시오. 무선 이어폰·헤드폰(블루투스)은 사용할 수 없습니다.</li><li>공간 음향(Spatial Audio), 음향 효과, 이퀄라이저(EQ), 노이즈 캔슬링 기능은 모두 꺼 주십시오.</li></ul>",
        "<ul><li><b>有線のヘッドホンのみ</b>を使用してください。ワイヤレス（Bluetooth）のイヤホン・ヘッドホンは使用できません。</li><li>空間オーディオ、音響効果、イコライザー（EQ）、ノイズキャンセリングの機能はすべてオフにしてください。</li></ul>",
        "<ul><li>Please use <b>wired headphones only</b>. Wireless (Bluetooth) earphones or headphones cannot be used.</li><li>Turn off spatial audio, sound effects, equaliser (EQ) and noise cancelling.</li></ul>"),
 "hpModel": ("사용하는 헤드폰의 제조사와 모델명", "使用するヘッドホンのメーカーと型番", "Headphone make and model"),
 "hpCheck": ("유선 헤드폰을 사용하고 있으며, 위의 기능을 모두 껐습니다.", "有線ヘッドホンを使用しており、上記の機能をすべてオフにしました。", "I am using wired headphones and have turned off all of the functions above."),

 "lrH": ("좌우 확인", "左右の確認", "Left–right check"),
 "lr": ("버튼을 누르면 한쪽 귀에서만 소리가 납니다. 들린 쪽을 골라 주십시오.", "ボタンを押すと、片方の耳だけから音が出ます。聞こえた側を選んでください。", "Press the button; a sound will play in one ear only. Choose the side you heard."),
 "left": ("왼쪽", "左", "Left"), "right": ("오른쪽", "右", "Right"),
 "lrWrong": ("헤드폰을 좌우 바꿔 착용했는지 확인해 주십시오. 처음부터 다시 확인합니다.", "ヘッドホンの左右が逆になっていないか確認してください。最初からもう一度確認します。", "Please check that the headphones are not worn the wrong way round. The check starts again."),
 "lrOk": ("확인되었습니다.", "確認できました。", "Confirmed."),

 "volH": ("음량 맞추기", "音量の調整", "Volume setting"),
 "vol": ("<p>이제부터 들을 소리 가운데 가장 큰 소리와 거의 같은 크기의 음악이 반복해서 재생됩니다.</p><p>먼저 음량을 작게 한 뒤 조금씩 올려, <b>가수의 목소리와 반주가 모두 분명하게 들리고, 30분 동안 들어도 불편하지 않은 크기</b>가 되도록 컴퓨터(또는 헤드폰)의 볼륨을 맞춰 주십시오.</p><p>맞춘 뒤에는 실험이 끝날 때까지 <b>볼륨을 바꾸지 마십시오.</b> 실험 중 소리의 크기가 조건마다 달라지는 것은 의도된 것입니다.</p>",
         "<p>実験で使う音のうち、最も大きい音とほぼ同じ大きさの音楽が繰り返し再生されます。</p><p>まず音量を小さめにしてから少しずつ上げ、<b>歌手の声と伴奏の両方がはっきり聞こえ、30分間聞き続けても不快ではない大きさ</b>になるように、コンピューター（またはヘッドホン）の音量を調整してください。</p><p>調整した後は、実験が終わるまで<b>音量を変えないでください。</b>なお、実験中は条件によって音の大きさが変わることがありますが、これは意図したものです。</p>",
         "<p>Music about as loud as the loudest sound in this experiment will play repeatedly.</p><p>Start with the volume low and raise it gradually. Adjust the volume of your computer (or headphones) so that <b>both the singer's voice and the accompaniment are clearly audible and the level stays comfortable for 30 minutes</b>.</p><p>After that, <b>do not change the volume</b> until the end of the experiment. Differences in loudness between sounds during the experiment are intended.</p>"),
 "volDone": ("볼륨을 맞췄습니다", "音量を調整しました", "I have set the volume"),
 "volLab": ("음량은 실험자가 안내하는 장치로 조절해 주십시오. 맞춘 뒤 실험자에게 알려 주십시오.", "音量は実験者が案内する機器で調整してください。調整が終わったら実験者に知らせてください。", "Use the device the experimenter shows you to set the volume, then tell the experimenter."),
 "volSetLab": ("음량 설정값 (맥 음량은 자동 입력, 다른 장치로 조절하면 실험자가 입력)", "音量の設定値（Macの音量は自動入力、他の機器で調整する場合は実験者が入力）", "Volume setting (Mac volume is filled in automatically; the experimenter types it if another device is used)"),
 "volSetOnline": ("맞춘 컴퓨터 음량 (선택, 알 수 있는 경우. 예: 50 또는 16칸 중 10칸)", "調整後のパソコンの音量（任意、分かる場合。例：50、または16段階中10）", "Computer volume after setting (optional, if you can tell; e.g. 50, or 10 of 16 steps)"),

 "insH": ("평가 방법", "評価の方法", "How to rate"),
 "ins": ("<p>각 소리를 들은 뒤 세 가지를 평가합니다. <b>평가하는 것은 소프라노의 노래(목소리)뿐입니다.</b> 오케스트라 반주는 판단에 넣지 마십시오. 답은 1~5 중에서 고릅니다.</p>"
         "<p><b>질문 1. 방향 — 노래가 가수 위치에서 들렸나요?</b><br>노래가 들린 위치가 무대 위 가수와 스피커 사이에서 어디쯤이었는지 고릅니다. 가수 위치면 5, 스피커 쪽이면 1입니다. 가수와 스피커의 한가운데면 3, 가수 쪽에 더 가까우면 4, 스피커 쪽에 더 가까우면 2를 고릅니다.<br>왼쪽·오른쪽 자리에서는 무대가 비스듬히 보입니다. <b>지금 앉아 있는 자리에서 본 가수의 위치</b>를 기준으로 판단해 주십시오.<br>위치를 판단하기 어려웠다면 가장 가깝다고 느낀 숫자를 고른 뒤 <b>'판단하기 어려웠다'</b>에도 표시해 주십시오.</p>"
         "<p><b>질문 2. 음색 — 기준음과 비교해 목소리가 자연스러웠나요?</b><br>각 자리에서 처음 들은 기준음(확성하지 않은 소리)과 비교해, 목소리에 부자연스러운 점이 있었는지 판단합니다. 질문 2는 음색만 판단합니다. 소리가 기준음보다 크거나 작다는 이유로 점수를 낮추지 마십시오. 1이나 2를 고르면 그 이유를 적는 칸이 나타나며, 적어야 다음으로 넘어갈 수 있습니다.</p>"
         "<p><b>질문 3. 안정성 — 노래가 한 점에 또렷하게 모여 들렸나요?</b><br>소리가 <b>어디에서 들렸는지와 관계없이</b>, 한 점에 또렷하게 모여 있었는지를 판단합니다. 둘로 갈라지거나 넓게 번져 들렸다면 낮게 평가합니다. 질문 3은 위치가 어디인지는 묻지 않습니다. 한 점에 모였는지만 판단합니다.</p>"
         "<table class='grid'><tr><th></th><th>한 점에 모임<br>(질문 3: 5점)</th><th>갈라짐·번짐<br>(질문 3: 1점)</th></tr><tr><th>가수 위치<br>(질문 1: 5점)</th><td>가수 위치에 또렷이 들린다</td><td>대체로 가수 쪽이지만 갈라지거나 번진다</td></tr><tr><th>스피커 쪽<br>(질문 1: 1점)</th><td>스피커 쪽에 또렷이 들린다</td><td>스피커 쪽에서 갈라지거나 번진다</td></tr></table>"
         "<p>예를 들어 노래가 <b>스피커 쪽에서 또렷하게</b> 들렸다면, 질문 1은 1점 쪽, 질문 3은 5점 쪽으로 평가합니다.</p>",
         "<p>各音を聞いた後、3つの項目を評価します。<b>評価するのはソプラノの歌（声）だけです。</b>オーケストラの伴奏は判断に含めないでください。回答は1〜5から選びます。</p>"
         "<p><b>質問1. 方向 — 歌は歌手の位置から聞こえましたか。</b><br>歌が聞こえた位置が、舞台上の歌手とスピーカーの間のどのあたりだったかを選びます。歌手の位置なら5、スピーカー側なら1です。歌手とスピーカーのちょうど中間なら3、歌手に近ければ4、スピーカーに近ければ2を選びます。<br>左・右の席からは舞台が斜めに見えます。<b>今座っている席から見た歌手の位置</b>を基準に判断してください。<br>位置の判断が難しかった場合は、最も近いと感じた数字を選んだうえで、<b>「判断が難しかった」</b>にも印を付けてください。</p>"
         "<p><b>質問2. 音色 — 基準音と比べて、声は自然でしたか。</b><br>各席で最初に聞いた基準音（拡声していない音）と比べて、声に不自然な点があったかを判断します。質問2では音色だけを判断します。基準音より音が大きい、または小さいという理由で点数を下げないでください。1または2を選ぶと理由を書く欄が表示され、記入すると次へ進めます。</p>"
         "<p><b>質問3. 安定性 — 歌は一点にはっきりまとまって聞こえましたか。</b><br>音が<b>どこから聞こえたかとは関係なく</b>、一点にはっきりまとまっていたかを判断します。二つに分かれたり、広くにじんだりして聞こえた場合は低く評価します。質問3では位置がどこかは問いません。一点にまとまっていたかだけを判断します。</p>"
         "<table class='grid'><tr><th></th><th>一点にまとまる<br>（質問3：5点）</th><th>分かれる・にじむ<br>（質問3：1点）</th></tr><tr><th>歌手の位置<br>（質問1：5点）</th><td>歌手の位置にはっきり聞こえる</td><td>おおむね歌手側だが、分かれたりにじんだりする</td></tr><tr><th>スピーカー側<br>（質問1：1点）</th><td>スピーカー側にはっきり聞こえる</td><td>スピーカー側で分かれたりにじんだりする</td></tr></table>"
         "<p>例えば、歌が<b>スピーカー側からはっきり</b>聞こえた場合は、質問1は1点寄り、質問3は5点寄りに評価します。</p>",
         "<p>After each sound, you will answer three questions. <b>Rate only the soprano's singing (voice).</b> Do not take the orchestral accompaniment into account. Each answer is a number from 1 to 5.</p>"
         "<p><b>Question 1. Direction — Did the singing come from the singer's position?</b><br>Choose where, between the singer on stage and the loudspeaker, the singing seemed to come from: 5 for the singer's position and 1 for the loudspeaker; 3 for exactly halfway, 4 if nearer the singer, 2 if nearer the loudspeaker.<br>From the left and right seats the stage is seen at an angle. Judge relative to <b>where the singer is as seen from the seat you are in now</b>.<br>If the position was hard to judge, choose the number that seemed closest and also tick <b>'Hard to judge'</b>.</p>"
         "<p><b>Question 2. Timbre — Compared with the reference, did the voice sound natural?</b><br>Compared with the reference sound you heard first at each seat (the sound without amplification), judge whether anything about the voice sounded unnatural. Question 2 is about timbre only. Do not lower the score because the sound is louder or quieter than the reference. If you choose 1 or 2, a box appears for the reason; you can go on once you have written it.</p>"
         "<p><b>Question 3. Stability — Did the singing sound clearly gathered at one point?</b><br><b>Regardless of where it came from</b>, judge whether the sound was clearly gathered at one point. If it split in two or was spread widely, rate it low. Question 3 does not ask where the sound was, only whether it was gathered at one point.</p>"
         "<table class='grid'><tr><th></th><th>At one point<br>(Q3: 5)</th><th>Split / spread<br>(Q3: 1)</th></tr><tr><th>Singer's position<br>(Q1: 5)</th><td>Clearly at the singer</td><td>Mostly towards the singer, but splits or spreads</td></tr><tr><th>Loudspeaker<br>(Q1: 1)</th><td>Clearly at the loudspeaker</td><td>Towards the loudspeaker, split or spread</td></tr></table>"
         "<p>For example, if the singing came <b>clearly from a loudspeaker</b>, rate Question 1 towards 1 and Question 3 towards 5.</p>"),

 "qzH": ("이해 확인", "理解の確認", "Check your understanding"),
 "qz": ("본 실험 전에, 질문의 뜻을 바르게 이해했는지 확인합니다. 각 상황에서 어떻게 답하면 되는지 골라 주십시오. 소리는 나오지 않습니다.", "本実験の前に、質問の意味を正しく理解しているかを確認します。それぞれの状況でどのように答えればよいかを選んでください。音は出ません。", "Before the main part, let us check that the questions are clear. For each situation, choose how you should answer. No sound is played."),
 "qz1": ("노래가 스피커 쪽에서 들렸지만, 한 점에 또렷하게 모여 있었습니다.", "歌はスピーカー側から聞こえましたが、一点にはっきりまとまっていました。", "The singing came from the loudspeaker, but it was clearly gathered at one point."),
 "qz2": ("노래가 가수 위치에서 들렸지만, 둘로 갈라지거나 넓게 번져 들렸습니다.", "歌は歌手の位置から聞こえましたが、二つに分かれたり、広くにじんだりして聞こえました。", "The singing came from the singer's position, but it split in two or was spread widely."),
 "qz3": ("기준음보다 소리가 조금 크게 들렸지만, 그 밖에 목소리에 부자연스러운 점은 없었습니다. 질문 2는?", "基準音より音が少し大きく聞こえましたが、それ以外に声の不自然な点はありませんでした。このとき、質問2はどう答えますか。", "The sound was a little louder than the reference, but nothing else about the voice sounded unnatural. Question 2?"),
 "qzHL": ("질문 1 낮게, 질문 3 높게", "質問1を低く、質問3を高く", "Question 1 low, Question 3 high"),
 "qzLH": ("질문 1 높게, 질문 3 낮게", "質問1を高く、質問3を低く", "Question 1 high, Question 3 low"),
 "qzHH": ("질문 1 높게, 질문 3 높게", "質問1を高く、質問3を高く", "Question 1 high, Question 3 high"),
 "qzLL": ("질문 1 낮게, 질문 3 낮게", "質問1を低く、質問3を低く", "Question 1 low, Question 3 low"),
 "qz3a": ("높게 (자연스러웠다)", "高く（自然だった）", "High (natural)"),
 "qz3b": ("낮게 (소리가 커졌으므로)", "低く（音が大きくなったので）", "Low (because it was louder)"),
 "qz1why": ("질문 1은 위치(가수인지 스피커인지), 질문 3은 한 점에 모였는지를 묻습니다. 스피커 쪽이므로 질문 1은 낮게, 한 점에 모였으므로 질문 3은 높게 답합니다.", "質問1は位置（歌手かスピーカーか）、質問3は一点にまとまっていたかを問います。スピーカー側なので質問1は低く、一点にまとまっていたので質問3は高く答えます。", "Question 1 asks about position (singer or loudspeaker); Question 3 asks whether the sound was gathered at one point. It came from the loudspeaker, so Question 1 is low; it was at one point, so Question 3 is high."),
 "qz2why": ("가수 위치이므로 질문 1은 높게, 갈라지거나 번졌으므로 질문 3은 낮게 답합니다. 위치와 모임 정도는 따로 판단합니다.", "歌手の位置なので質問1は高く、分かれたりにじんだりしたので質問3は低く答えます。位置とまとまりは別々に判断します。", "It came from the singer, so Question 1 is high; it split or spread, so Question 3 is low. Position and gathering are judged separately."),
 "qz3why": ("소리의 크기는 질문 2에서 판단하지 않습니다. 크기 말고 부자연스러운 점이 없었다면 높게 답합니다.", "音の大きさは質問2では判断しません。大きさ以外に不自然な点がなければ高く答えます。", "Loudness is not part of Question 2. If nothing apart from loudness sounded unnatural, answer high."),
 "qzRef": ("평가 화면에서 답할 세 질문입니다. 아래 문제를 풀 때 참고하십시오(여기서는 답하지 않습니다).", "評価画面で答える3つの質問です。下の問題を解く際に参考にしてください（ここでは回答しません）。", "These are the three questions you will answer on the rating screen. Use them for the items below (no answers here)."),
 "qzCheck": ("확인", "確認", "Check"), "qzRetry": ("다시 확인", "もう一度確認", "Check again"),
 "trialHint": ("소리는 자동으로 재생됩니다. 들으면서 바로 답할 수 있고, {s}초 이상 들으면 다음으로 넘어갈 수 있습니다. 다시 들을 수도 있습니다.", "音は自動的に再生されます。再生中でも回答でき、{s}秒以上聞くと「次へ」を押せるようになります。もう一度聞くこともできます。", "The sound starts by itself. You can answer while listening and go on after {s} seconds. You may listen again."),
 "q1": ("질문 1. 방향: 노래가 가수 위치에서 들렸나요?", "質問1. 方向：歌は歌手の位置から聞こえましたか。", "Question 1. Direction: Did the singing come from the singer's position?"),
 "q1a": ("스피커 쪽에서 들렸다", "スピーカー側から聞こえた", "From the loudspeaker"), "q1b": ("가수 위치에서 들렸다", "歌手の位置から聞こえた", "From the singer"),
 "q1dk": ("판단하기 어려웠다", "判断が難しかった", "Hard to judge"),
 "q2why": ("그 점수를 고른 이유를 적어 주세요", "その点数を選んだ理由を書いてください", "Please write why you chose this score"),
 "q2": ("질문 2. 음색: 기준음과 비교해 목소리가 자연스러웠나요?", "質問2. 音色：基準音と比べて、声は自然でしたか。", "Question 2. Timbre: Compared with the reference, did the voice sound natural?"),
 "q2a": ("부자연스러웠다", "不自然だった", "Unnatural"), "q2b": ("자연스러웠다", "自然だった", "Natural"),
 "q3": ("질문 3. 안정성: 노래가 한 점에 또렷하게 모여 들렸나요?", "質問3. 安定性：歌は一点にはっきりまとまって聞こえましたか。", "Question 3. Stability: Did the singing sound clearly gathered at one point?"),
 "q3a": ("갈라지거나 넓게 번졌다", "分かれたり、広くにじんだりした", "Split or spread"), "q3b": ("한 점에 또렷이 모였다", "一点にはっきりまとまった", "Clearly at one point"),
 "progress": ("{seat} 자리 · {n} / {of}", "{seat}の席 · {n} / {of}", "{seat} seat · {n} / {of}"),
 "practiceTag": ("연습 {n} / {of} · {seat} 자리", "練習 {n} / {of} · {seat}の席", "Practice {n} / {of} · {seat} seat"),

 "pracH": ("연습", "練習", "Practice"),
 "prac": ("본 실험 전에 연습으로 4개의 소리를 들어 봅니다. 평가 방법에 익숙해지기 위한 것이며, 결과는 기록되지 않습니다. 연습에서 듣는 소리는 본 실험과 다른 구간의 음악입니다.", "本実験の前に、練習として4つの音を聞きます。評価の方法に慣れるためのもので、結果は記録されません。練習では、本実験とは別の部分の音楽を使います。", "Before the main part, you will hear four sounds for practice. This is to get used to rating; the answers are not recorded. The practice sounds use a different passage of the music from the main part."),
 "pracEnd": ("연습이 끝났습니다. 이제 본 실험을 시작합니다. 지금부터는 자리와 자리 사이의 휴식 화면에서만 쉴 수 있습니다.", "練習が終わりました。これから本実験を始めます。ここからは、席と席の間の休憩画面でのみ休憩できます。", "Practice is finished. The main part starts now. From now on you can rest only on the break screens between seats."),

 "seatH": ("{seat} 자리입니다.", "{seat}の席です。", "You are in the {seat} seat."),
 "seatView": ("화면은 이 자리에서 본 무대 모습입니다.", "画面は、この席から見た舞台の様子です。", "The picture shows the stage as seen from this seat."),
 "seatRef": ("먼저 <b>기준음</b>을 한 번 들려드립니다. 이 자리에서 들리는, <b>확성하지 않은 소리</b>입니다. 질문 2(음색)는 이 기준음과 비교해 판단합니다. 기준음은 이 자리에서 한 번만 재생되니 집중해서 들으십시오.", "まず<b>基準音</b>を一度お聞かせします。この席で聞こえる、<b>拡声していない音</b>です。質問2（音色）は、この基準音と比べて判断します。基準音はこの席では一度しか再生されませんので、集中して聞いてください。", "First you will hear the <b>reference sound</b> once. It is the sound at this seat <b>without amplification</b>. Question 2 (timbre) is judged against this reference. It plays only once at this seat, so listen carefully."),
 "seatCount": ("이어서 이 자리에서 {count}개의 소리를 평가합니다.", "続いて、この席で{count}個の音を評価します。", "Then you will rate {count} sounds at this seat."),
 "refPlay": ("기준음 재생", "基準音を再生", "Play the reference"), "refPlaying": ("기준음 재생 중…", "基準音を再生中…", "Playing the reference…"),

 "stage0": ("준비", "準備", "Setup"), "stage1": ("안내", "説明", "Instructions"), "stage2": ("연습", "練習", "Practice"), "stage3": ("본 실험", "本実験", "Main part"), "stage4": ("마무리", "終了", "Finish"),
 "brkDone": ("{seat} 자리가 끝났습니다", "{seat}の席が終わりました", "The {seat} seat is finished"),
 "brkNextN": ("다음 · {count}개", "次 · {count}個", "Next · {count} sounds"), "brkN": ("{count}개", "{count}個", "{count} sounds"),
 "breakH": ("휴식", "休憩", "Break"),
 "brk": ("쉴 수 있는 것은 여기서뿐입니다. 휴식은 1분 정도로 하고, 준비가 되면 다음 자리로 넘어가십시오. 헤드폰은 벗어도 되지만, 다시 쓸 때 좌우를 확인하십시오. <b>볼륨은 바꾸지 마십시오.</b>", "休憩できるのはここだけです。休憩は1分程度とし、準備ができたら次の席に進んでください。ヘッドホンは外しても構いませんが、付け直すときは左右を確認してください。<b>音量は変えないでください。</b>", "This is the only place to take a break. Rest for about one minute, then go on to the next seat. You may take the headphones off; check left and right when you put them back on. <b>Do not change the volume.</b>"),
 "brkNext": ("다음 자리로", "次の席へ", "Go to the next seat"),

 "postH": ("마지막 질문", "事後アンケート", "Final questions"),
 "p1": ("질문 1(방향)과 질문 3(안정성)을 구분해서 판단하기 어려웠습니까?", "質問1（方向）と質問3（安定性）を区別して判断するのは難しかったですか。", "Was it difficult to tell Question 1 (direction) and Question 3 (stability) apart?"),
 "pLo": ("전혀 아니다", "全くそう思わない", "Not at all"), "pHi": ("매우 그렇다", "非常にそう思う", "Very much"),
 "p2": ("노래가 불안정하게 들렸을 때, 주로 어떻게 들렸습니까? (해당하는 것을 모두 선택)", "歌が不安定に聞こえたとき、主にどのように聞こえましたか。（当てはまるものをすべて選択）", "When the singing sounded unstable, how did it mainly sound? (choose all that apply)"),
 "p2a": ("둘로 갈라짐", "二つに分かれた", "Split in two"), "p2b": ("위치가 움직임", "位置が動いた", "Moved"), "p2c": ("넓게 번짐", "広くにじんだ", "Spread widely"), "p2d": ("기타", "その他", "Other"),
 "p3": ("실험 중 피로를 느꼈습니까?", "実験中に疲れを感じましたか。", "Did you feel tired during the experiment?"),
 "p4": ("음악 또는 음향 관련 경력(전공·직업 포함, 년)", "音楽または音響に関する経験年数（専攻・職業を含む）", "Years of experience in music or audio (including study and work)"),
 "p5": ("청력에 이상을 느끼고 있습니까?", "現在、聴覚に異常を感じていますか。", "Do you notice any problems with your hearing?"),
 "yes": ("예", "はい", "Yes"), "no": ("아니오", "いいえ", "No"), "dk": ("모르겠다", "分からない", "Don't know"),
 "p7": ("이전에 이 실험(동작 확인 포함)에 참여한 적이 있습니까?", "以前にこの実験（動作確認を含む）に参加したことがありますか。", "Have you taken part in this experiment before (including a trial run)?"),
 "p6": ("기타 의견", "その他のご意見", "Other comments"),
 "submit": ("제출", "送信", "Submit"),

 "endH": ("종료", "終了", "End"),
 "sending": ("결과를 전송하는 중입니다…", "結果を送信しています…", "Sending your answers…"),
 "endOk": ("참여해 주셔서 감사합니다. 결과가 전송되었습니다.", "ご参加いただき、ありがとうございました。結果は送信されました。", "Thank you for taking part. Your answers have been sent."),
 "endFail": ("참여해 주셔서 감사합니다. 결과를 전송하지 못했습니다. 아래 버튼으로 결과 파일을 내려받아 실험자에게 보내 주십시오.", "ご参加いただき、ありがとうございました。結果を送信できませんでした。下のボタンで結果ファイルをダウンロードし、実験者に送ってください。", "Thank you for taking part. Your answers could not be sent. Please download the results file with the button below and send it to the experimenter."),
 "endCode": ("참가자 코드: <b>{pid}</b><br>동의를 철회할 때 필요합니다. 적어 두십시오.", "参加者コード：<b>{pid}</b><br>同意を撤回する際に必要です。控えておいてください。", "Participant code: <b>{pid}</b><br>You need it to withdraw your consent. Please note it down."),
 "download": ("결과 파일 내려받기", "結果ファイルをダウンロード", "Download results file"),
}
here = os.path.dirname(os.path.abspath(__file__))
for i, lang in enumerate(("ko", "ja", "en")):
    json.dump({k: v[i] for k, v in T.items()}, open(os.path.join(here, "..", "web", "i18n", lang + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(T), "keys x 3 languages")

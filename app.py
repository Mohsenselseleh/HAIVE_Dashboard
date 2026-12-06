import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
st.set_page_config(page_title='HAIVE | Protection Analytics',page_icon='🛡️',layout='wide')
st.markdown('''<style>.block-container{padding-top:2rem;max-width:1450px} [data-testid="stMetric"]{border:1px solid #8191a344;border-radius:12px;padding:16px} </style>''',unsafe_allow_html=True)
st.title('HAIVE | Protection Analytics')
st.caption('Entrepreneur protection • Canadian dollars • Research estimates, not insurance quotes')
profiles={'David':(44,400000,18000),'Arun':(35,200000,10000),'Ben':(60,450000,40000)}
with st.sidebar:
 st.header('Plan configuration')
 owner=st.selectbox('Owner',list(profiles)); age,inc,bud=profiles[owner]
 income=st.number_input('Annual insurable income',min_value=0,value=inc,key='income_'+owner)
 budget=st.number_input('Annual premium budget',min_value=0,value=bud,key='budget_'+owner)
 plan=st.radio('Plan',['Flex','Balanced','Legacy'],horizontal=True)
 life=st.select_slider('Overall life coverage',options=[500000,750000,1000000,1500000,2000000,2500000,3000000],value=2000000,format_func=lambda x:f'${x:,}')
 ci=st.slider('CI share of pool (%)',0,100,25)/100
 di=st.slider('DI share of pool (%)',0,100,100)/100
 dropci=st.checkbox('Drop CI later'); dropdi=st.checkbox('Drop DI later')
 basis=st.radio('Pricing basis',['Age-matched','Age-44 reference'])
 months=st.slider('Eligible DI months in claim example',0,120,12)
 wait=st.number_input('Waiting period (months)',0,24,3)
known=owner=='David' or basis=='Age-44 reference'
ref=3329.88 if known else None
protected=life*{'Flex':0,'Balanced':.25,'Legacy':.5}[plan]; pool=life-protected
money=lambda x: 'Need rates / inputs' if x is None else f'${x:,.2f}'
def calc(c,d):
 ccap=pool*c; dcap=pool*d; monthly=min(dcap*.005,income*.6/12) if income>0 else (0 if dcap==0 else None)
 if known:
  lp=3728.64*pool/2000000 if ccap==dcap==0 else ref*pool/500000*.28
  cp=ref*.46*ccap/125000
  dp=ref*.26*monthly/2500 if monthly is not None else None
  wp=20724.36*protected/500000 if protected<=500000 else (20724.36+(protected-500000)*(41109.72-20724.36)/500000 if protected<=1000000 else 41109.72+(protected-1000000)*(82219.44-41109.72)/1000000)
 else: lp=cp=dp=wp=None
 parts=[lp,cp,dp,wp]; premium=sum(parts) if all(x is not None for x in parts) else None
 return dict(ci=ccap,di=dcap,monthly=monthly,premium=premium,parts=parts,protected=protected,pool=pool)
a=calc(ci,di); b=calc(0 if dropci else ci,0 if dropdi else di)
syn=dict(ci=life*.25,di=life,monthly=life*.005,premium=ref*life/500000 if known and (age<=50 or basis=='Age-44 reference') else None,protected=0,pool=life)
if basis=='Age-44 reference': st.warning('Age-44 reference: David’s pricing rates, not actual owner-specific quotes.')
elif not known: st.warning('Age-matched pricing unavailable for this owner. Benefits can be modeled; premiums cannot.')
if age>50: st.warning('Synergy is outside the workbook’s maximum issue age; its benefit comparison is hypothetical.')
cols=st.columns(4)
for col,label,val in zip(cols,['Shared pool','Protected whole life','Monthly DI maximum','Annual premium estimate'],[pool,protected,a['monthly'],a['premium']]): col.metric(label,money(val))
t1,t2,t3,t4=st.tabs(['Coverage overview','Pricing & budget','Claim simulator','Renewal credit'])
with t1:
 l,r=st.columns(2)
 with l:
  st.plotly_chart(px.pie(names=['Protected whole life','Shared pool'],values=[protected,pool],hole=.65,title='Life coverage allocation',color_discrete_sequence=['#315d91','#0b9b88']),use_container_width=True)
 with r:
  st.plotly_chart(px.bar(x=['CI maximum','DI lifetime ceiling'],y=[a['ci'],a['di']],labels={'x':'Benefit','y':'CAD'},title='Overlapping limits within shared pool'),use_container_width=True)
 st.info('CI and DI limits overlap. Total payments cannot exceed the shared pool plus protected whole life.')
 rows={'Life before claims':[life]*3,'Protected whole life':[protected,protected,0],'Shared pool':[pool,pool,life],'Maximum CI':[a['ci'],b['ci'],syn['ci']],'Total DI ceiling':[a['di'],b['di'],syn['di']],'Monthly DI':[a['monthly'],b['monthly'],syn['monthly']],'Annual premium':[a['premium'],b['premium'],syn['premium']]}
 st.dataframe(pd.DataFrame(rows,index=['At purchase','After drops','Scaled Synergy']).T.map(money),use_container_width=True)
with t2:
 if a['premium'] is not None:
  c1,c2,c3=st.columns(3); c1.metric('Monthly cost',money(a['premium']/12)); c2.metric('Budget remaining',money(budget-a['premium'])); c3.metric('After-drop estimate',money(b['premium']))
  df=pd.DataFrame({'Component':['Pool life','Critical illness','Disability','Whole life'],'At purchase':a['parts'],'After drops':b['parts']})
  st.plotly_chart(px.bar(df,x='Component',y=['At purchase','After drops'],barmode='group',title='Annual premium components'),use_container_width=True)
  fig=go.Figure(go.Indicator(mode='gauge+number',value=a['premium'],number={'prefix':'$'},title={'text':'Annual budget utilization'},gauge={'axis':{'range':[0,max(budget,a['premium'],1)*1.2]},'threshold':{'line':{'color':'red','width':4},'value':budget}})); st.plotly_chart(fig,use_container_width=True)
 else: st.info('Select age-44 reference to explore illustrative pricing, or obtain owner-specific rates.')
with t3:
 def claim(p):
  if p['monthly'] is None:return [None]*3
  paid=min(p['di'],p['monthly']*min(months,max(0,(65-age)*12-wait)))
  illness=min(p['ci'],max(0,p['pool']-paid)); return [paid,illness,life-paid-illness]
 data=pd.DataFrame([claim(p) for p in [a,b,syn]],index=['At purchase','After drops','Scaled Synergy'],columns=['Disability','Critical illness','Remaining death'])
 st.plotly_chart(px.bar(data,barmode='stack',title='Sequential claim payments',labels={'value':'CAD','index':'Plan'}),use_container_width=True)
 st.dataframe(data.map(money),use_container_width=True)
 st.caption('Separate no-claim case: life cover after age 65 without conversion = '+money(protected))
with t4:
 direction=st.selectbox('Credit direction',['None','CI/DI to life','Life to CI/DI']); share=st.slider('Eligible premium share (%)',0,100,20)/100; prob=st.slider('Eligible claim-free renewal probability (%)',0,100,100)/100
 quote=st.number_input('Optional paid-up life cost per $1,000',min_value=0.0,value=0.0)
 if a['premium'] is not None and b['premium'] is not None:
  lp,cp,dp,wp=a['parts']; l2,c2,d2,w2=b['parts']; source,target=(cp+dp,l2+w2) if direction=='CI/DI to life' else ((lp,c2+d2) if direction!='None' else (0,0)); credit=min(source*share,target); funding=credit*prob
  for col,label,val in zip(st.columns(3),['Credit if eligible','Annual funding','Base + funding'],[credit,funding,a['premium']+funding]):col.metric(label,money(val))
  st.write('Budget remaining after funding:',money(budget-a['premium']-funding))
  if direction=='CI/DI to life' and quote>0:st.write('Alternative extra paid-up life:',money(credit/quote*1000))
 else: st.info('Premium rates required to calculate credit.')
 st.caption('Illustrative credit only; apply once, not as cash or rider reinstatement.')
st.divider(); st.caption('Source: HAIVE Shared Pool Calculator, Plan calculator rows 6–84. Linear premium scaling is not an actuarially validated quote. No guaranteed savings or eligibility.')


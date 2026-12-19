import plistlib, uuid, json
U = lambda: str(uuid.uuid4()).upper()
OBJ = '\ufffc'

def out(uid, name):  # reference to an action's output
    return {'Type': 'ActionOutput', 'OutputUUID': uid, 'OutputName': name}
def var(name):
    return {'Type': 'Variable', 'VariableName': name}
def tok(*parts):
    """Text token string from parts: str or attachment dict"""
    s, att = '', {}
    for p in parts:
        if isinstance(p, str): s += p
        else:
            att['{%d, 1}' % len(s)] = p; s += OBJ
    return {'Value': {'string': s, 'attachmentsByRange': att}, 'WFSerializationType': 'WFTextTokenString'}
def attach(a):
    return {'Value': a, 'WFSerializationType': 'WFTextTokenAttachment'}
def act(ident, **params):
    return {'WFWorkflowActionIdentifier': 'is.workflow.actions.' + ident, 'WFWorkflowActionParameters': params}

UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 15_7_3) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Safari/605.1.15'
CLIENT = {'clientName': 'VISIONOS', 'clientVersion': '1.02', 'deviceMake': 'Apple', 'deviceModel': 'RealityDevice17,1',
          'osName': 'visionOS', 'osVersion': '26.5.23O471', 'hl': 'fr', 'gl': 'FR'}
A = []
inp = {'Type': 'ExtensionInput'}

# 1. Lien : entrée du menu Partager (sinon presse-papiers, réglé plus bas)
u_txt = U(); A.append(act('gettext', UUID=u_txt, WFTextActionText=tok(inp)))
# 2. ID de la vidéo
u_m = U(); A.append(act('text.match', UUID=u_m, WFMatchTextPattern=r'(?:v=|youtu\.be/|shorts/|live/|embed/)([A-Za-z0-9_-]{11})',
                        WFMatchTextCaseSensitive=False, text=tok(out(u_txt, 'Texte'))))
u_g = U(); A.append(act('text.match.getgroup', UUID=u_g, matches=attach(out(u_m, 'Correspondances')), WFGetGroupType='Group At Index', WFGroupIndex=1))
gid = U()
A.append(act('conditional', GroupingIdentifier=gid, WFControlFlowMode=0, WFCondition=101,
             WFInput={'Type': 'Variable', 'Variable': attach(out(u_g, 'Groupe'))}))
A.append(act('alert', WFAlertActionTitle='Genetic DL', WFAlertActionMessage="Aucun lien YouTube trouvé. Partage une vidéo depuis YouTube, ou copie son lien avant de lancer le raccourci.", WFAlertActionCancelButtonShown=False))
A.append(act('exit'))
A.append(act('conditional', GroupingIdentifier=gid, WFControlFlowMode=2))
A.append(act('setvariable', WFVariableName='VideoID', WFInput=attach(out(u_g, 'Groupe'))))

# 3. Réglages lus sur GitHub (modifiables sans réinstaller le raccourci)
u_cfgdl = U(); A.append(act('downloadurl', UUID=u_cfgdl, WFURL='https://raw.githubusercontent.com/54s6h64wdz-web/GeneticTools/main/genetic-dl/config.json', WFHTTPMethod='GET'))
u_cfg = U(); A.append(act('detect.dictionary', UUID=u_cfg, WFInput=attach(out(u_cfgdl, 'Contenu de l’URL'))))
A.append(act('setvariable', WFVariableName='Config', WFInput=attach(out(u_cfg, 'Dictionnaire'))))
def cfg(key, name):
    u = U(); A.append(act('getvalueforkey', UUID=u, WFDictionaryKey=key, WFInput=attach(var('Config')), WFGetDictionaryValueType='Value'))
    A.append(act('setvariable', WFVariableName=name, WFInput=attach(out(u, 'Valeur du dictionnaire'))))
for k in ('clientName','clientVersion','deviceMake','deviceModel','osName','osVersion','userAgent','headerName'):
    cfg(k, 'c_' + k)

# 4. Demande à YouTube, corps en JSON natif
def d_items(pairs):
    items = []
    for k, v in pairs:
        if isinstance(v, list):
            items.append({'WFItemType': 1, 'WFKey': tok(k), 'WFValue': {'Value': {'Value': {'WFDictionaryFieldValueItems': d_items(v)}, 'WFSerializationType': 'WFDictionaryFieldValue'}, 'WFSerializationType': 'WFDictionaryFieldValue'}})
        else:
            items.append({'WFItemType': 0, 'WFKey': tok(k), 'WFValue': tok(*v) if isinstance(v, tuple) else tok(v)})
    return items
client = [(k, (var('c_' + k),)) for k in ('clientName','clientVersion','deviceMake','deviceModel','osName','osVersion')] + [('hl','fr'),('gl','FR')]
json_body = {'Value': {'WFDictionaryFieldValueItems': d_items([('context', [('client', client)]), ('videoId', (var('VideoID'),))])},
             'WFSerializationType': 'WFDictionaryFieldValue'}
def headers(d):
    return {'Value': {'WFDictionaryFieldValueItems': [
        {'WFItemType': 0, 'WFKey': tok(k), 'WFValue': tok(*v) if isinstance(v, tuple) else tok(v)} for k, v in d.items()]}, 'WFSerializationType': 'WFDictionaryFieldValue'}
def request(visitor):
    pairs = list(client)
    hdr = {'User-Agent': (var('c_userAgent'),), 'X-YouTube-Client-Name': (var('c_headerName'),),
           'X-YouTube-Client-Version': (var('c_clientVersion'),), 'Origin': 'https://www.youtube.com'}
    if visitor:
        pairs.append(('visitorData', (var('VD'),)))
        hdr['X-Goog-Visitor-Id'] = (var('VD'),)
    body = {'Value': {'WFDictionaryFieldValueItems': d_items([('context', [('client', pairs)]), ('videoId', (var('VideoID'),)),
            ('playbackContext', [('contentPlaybackContext', [('html5Preference', 'HTML5_PREF_WANTS')])])])},
            'WFSerializationType': 'WFDictionaryFieldValue'}
    u = U(); A.append(act('downloadurl', UUID=u, WFURL='https://www.youtube.com/youtubei/v1/player?prettyPrint=false',
        WFHTTPMethod='POST', ShowHeaders=True, WFHTTPBodyType='JSON', WFJSONValues=body, WFHTTPHeaders=headers(hdr)))
    t = U(); A.append(act('gettext', UUID=t, WFTextActionText=tok(out(u, 'Contenu de l’URL'))))
    A.append(act('setvariable', WFVariableName='Brut', WFInput=attach(out(t, 'Texte'))))

request(False)
# Contrôle anti-robot : on reprend l'identifiant visiteur donné par YouTube et on redemande
cv = U()
A.append(act('conditional', GroupingIdentifier=cv, WFControlFlowMode=0, WFCondition=999, WFConditionalActionString='adaptiveFormats',
             WFInput={'Type': 'Variable', 'Variable': attach(var('Brut'))}))
u_d1 = U(); A.append(act('detect.dictionary', UUID=u_d1, WFInput=attach(var('Brut'))))
u_vd = U(); A.append(act('getvalueforkey', UUID=u_vd, WFDictionaryKey='responseContext.visitorData',
                         WFInput=attach(out(u_d1, 'Dictionnaire')), WFGetDictionaryValueType='Value'))
A.append(act('setvariable', WFVariableName='VD', WFInput=attach(out(u_vd, 'Valeur du dictionnaire'))))
request(True)
A.append(act('conditional', GroupingIdentifier=cv, WFControlFlowMode=2))

c0 = U()
A.append(act('conditional', GroupingIdentifier=c0, WFControlFlowMode=0, WFCondition=999, WFConditionalActionString='adaptiveFormats',
             WFInput={'Type': 'Variable', 'Variable': attach(var('Brut'))}))
A.append(act('alert', WFAlertActionTitle='YouTube a répondu sans audio (2 essais)', WFAlertActionCancelButtonShown=False,
             WFAlertActionMessage=tok(var('Brut'))))
A.append(act('exit'))
A.append(act('conditional', GroupingIdentifier=c0, WFControlFlowMode=2))
u_dict = U(); A.append(act('detect.dictionary', UUID=u_dict, WFInput=attach(var('Brut'))))
A.append(act('setvariable', WFVariableName='Reponse', WFInput=attach(out(u_dict, 'Dictionnaire'))))
u_title = U(); A.append(act('getvalueforkey', UUID=u_title, WFDictionaryKey='videoDetails.title',
                            WFInput=attach(var('Reponse')), WFGetDictionaryValueType='Value'))
A.append(act('setvariable', WFVariableName='Titre', WFInput=attach(out(u_title, 'Valeur du dictionnaire'))))
u_fmts = U(); A.append(act('getvalueforkey', UUID=u_fmts, WFDictionaryKey='streamingData.adaptiveFormats',
                           WFInput=attach(var('Reponse')), WFGetDictionaryValueType='Value'))

# 4. Meilleur audio AAC : itag 141 (256 kbit/s) si dispo, sinon 140 (128 kbit/s)
rid = U()
A.append(act('repeat.each', GroupingIdentifier=rid, WFControlFlowMode=0, WFInput=attach(out(u_fmts, 'Valeur du dictionnaire'))))
item = {'Type': 'Variable', 'VariableName': 'Repeat Item'}
u_itag = U(); A.append(act('getvalueforkey', UUID=u_itag, WFDictionaryKey='itag', WFInput=attach(item), WFGetDictionaryValueType='Value'))
u_itxt = U(); A.append(act('gettext', UUID=u_itxt, WFTextActionText=tok(out(u_itag, 'Valeur du dictionnaire'))))
for itag in ('141', '140'):
    c = U()
    A.append(act('conditional', GroupingIdentifier=c, WFControlFlowMode=0, WFCondition=4, WFConditionalActionString=itag,
                 WFInput={'Type': 'Variable', 'Variable': attach(out(u_itxt, 'Texte'))}))
    u_url = U(); A.append(act('getvalueforkey', UUID=u_url, WFDictionaryKey='url', WFInput=attach(item), WFGetDictionaryValueType='Value'))
    A.append(act('setvariable', WFVariableName='URL' + itag, WFInput=attach(out(u_url, 'Valeur du dictionnaire'))))
    A.append(act('conditional', GroupingIdentifier=c, WFControlFlowMode=2))
A.append(act('repeat.each', GroupingIdentifier=rid, WFControlFlowMode=2))

c = U()
A.append(act('conditional', GroupingIdentifier=c, WFControlFlowMode=0, WFCondition=100,
             WFInput={'Type': 'Variable', 'Variable': attach(var('URL141'))}))
A.append(act('setvariable', WFVariableName='AudioURL', WFInput=attach(var('URL141'))))
A.append(act('conditional', GroupingIdentifier=c, WFControlFlowMode=1))
A.append(act('setvariable', WFVariableName='AudioURL', WFInput=attach(var('URL140'))))
A.append(act('conditional', GroupingIdentifier=c, WFControlFlowMode=2))

# 5. Rien trouvé : on affiche la raison donnée par YouTube
c = U()
A.append(act('conditional', GroupingIdentifier=c, WFControlFlowMode=0, WFCondition=101,
             WFInput={'Type': 'Variable', 'Variable': attach(var('AudioURL'))}))
A.append(act('alert', WFAlertActionTitle='YouTube a refusé', WFAlertActionCancelButtonShown=False,
             WFAlertActionMessage=tok('Pas de piste m4a. Réponse : ', var('Brut'))))
A.append(act('exit'))
A.append(act('conditional', GroupingIdentifier=c, WFControlFlowMode=2))

# 6. Téléchargement depuis l'iPhone
u_url2 = U(); A.append(act('url', UUID=u_url2, WFURLActionURL=tok(var('AudioURL'))))
u_dl = U(); A.append(act('downloadurl', UUID=u_dl, WFURL=tok(out(u_url2, 'URL')), WFHTTPMethod='GET', ShowHeaders=True,
                         WFHTTPHeaders=headers({'User-Agent': (var('c_userAgent'),)})))
u_m4a = U(); A.append(act('setitemname', UUID=u_m4a, WFInput=attach(out(u_dl, 'Contenu de l’URL')),
                          WFName=tok(var('Titre'), '.m4a'), WFDontIncludeFileExtension=True))
A.append(act('documentpicker.save', WFInput=attach(out(u_m4a, 'Renamed Item')), WFAskWhereToSave=True, WFSaveFileOverwrite=False))

wf = {
  'WFWorkflowMinimumClientVersion': 900, 'WFWorkflowMinimumClientVersionString': '900', 'WFWorkflowClientVersion': '2607.0.5',
  'WFWorkflowIcon': {'WFWorkflowIconStartColor': 4282601983, 'WFWorkflowIconGlyphNumber': 61440},
  'WFWorkflowTypes': ['ActionExtension'], 'WFWorkflowHasShortcutInputVariables': True,
  'WFWorkflowInputContentItemClasses': ['WFURLContentItem', 'WFStringContentItem', 'WFSafariWebPageContentItem'],
  'WFWorkflowNoInputBehavior': {'Name': 'WFWorkflowNoInputBehaviorGetClipboard', 'Parameters': {}},
  'WFWorkflowImportQuestions': [], 'WFWorkflowOutputContentItemClasses': [], 'WFQuickActionSurfaces': [],
  'WFWorkflowActions': A,
}
with open('/home/claude/gdl/Genetic DL.shortcut', 'wb') as f:
    plistlib.dump(wf, f, fmt=plistlib.FMT_BINARY)
print(len(A), 'actions')

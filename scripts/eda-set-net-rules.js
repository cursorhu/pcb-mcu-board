const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const current = await eda.pcb_Drc.getCurrentRuleConfiguration();
const config = JSON.parse(JSON.stringify(current.config));
const track = config.Physics.Track;
const source = Object.values(track).find(rule=>rule.isSetDefault);
if (!source || source.unit!=='mm') throw new Error('Track API unit/schema mismatch');
const profiles = {
  MCU_POWER_NECK8:{min:8,nominal:16},
  MCU_3V3_KELVIN6:{min:6,nominal:16},
  MCU_BUS10:{min:10,nominal:10},
  MCU_ANALOG8:{min:8,nominal:8}
};
for (const [name,width] of Object.entries(profiles)) {
  const rule = JSON.parse(JSON.stringify(source));
  rule.editName = name;
  rule.isSetDefault = false;
  for (const layer of [1,2,15,16]) rule.form.data[layer]={minValue:width.min*0.0254,defaultValue:width.nominal*0.0254,maxValue:2.54};
  track[name] = rule;
}
const differential = config.Physics['Differential Pair'].differentialPair.form;
for (const layer of [1,2]) {
  differential.strokeWidthTables.data[layer]={minValue:0.127,defaultValue:0.1397,maxValue:0.254};
  differential.diffPairSpacingTables.data[layer]={minValue:0.1524,defaultValue:0.1524,maxValue:null};
}
differential.differentailPairLenTolerMax = 1;
const netRules = await eda.pcb_Drc.getNetRules();
const assignments = {
  MCU_POWER_NECK8:['VBUS_USB','+5V_SYS','+5V_DUT','LIN_VSUP','LIN_12V_IN','BUCK_SW'],
  MCU_3V3_KELVIN6:['+3V3'],
  MCU_BUS10:['CAN_H','CAN_L','LIN_BUS','LIN_PULLUP','CAN_TERM'],
  MCU_ANALOG8:['VDDA_3V3','VREF_3V3']
};
const changed = [];
function assign(entry) {
  for (const [name,nets] of Object.entries(assignments)) {
    if (entry.type==='net' && nets.includes(entry.name)) {
      entry.Track = name;
      changed.push({net:entry.name,track:name});
    }
  }
  for (const child of entry.sub ?? []) assign(child);
}
for (const entry of netRules) assign(entry);
if (!await eda.pcb_Drc.overwriteCurrentRuleConfiguration(config)) throw new Error('Rule config write failed');
if (!await eda.pcb_Drc.overwriteNetRules(netRules)) throw new Error('Net rule write failed');
const actualConfig = await eda.pcb_Drc.getCurrentRuleConfiguration();
const actualRules = await eda.pcb_Drc.getNetRules();
for (const [name,width] of Object.entries(profiles)) {
  const actual = actualConfig.config.Physics.Track[name];
  if (!actual || Math.abs(actual.form.data[1].defaultValue-width.nominal*0.0254)>1e-6) throw new Error(`Rule readback mismatch ${name}`);
}
for (const change of changed) {
  const all = actualRules.flatMap(entry=>entry.type==='netClass' ? entry.sub : [entry]);
  if (all.find(entry=>entry.name===change.net)?.Track!==change.track) throw new Error(`Net rule mismatch ${change.net}`);
}
await eda.pcb_Document.save();
return {changed,profiles:actualConfig.config.Physics.Track,netRules:actualRules};

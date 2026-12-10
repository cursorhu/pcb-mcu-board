const schematic = '9b1ef864e3e9bf8c';
const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo(schematic);
let page = pages.find(item=>item.name==='P6');
const uuid = page?.uuid ?? await eda.dmt_Schematic.createSchematicPage(schematic);
if (!uuid) throw new Error('Expansion page creation failed');
if (!page) await eda.dmt_Schematic.modifySchematicPageName(uuid,'P6');
return {uuid,pages:await eda.dmt_Schematic.getAllSchematicPagesInfo(schematic)};

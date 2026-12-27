import test from "node:test";
import assert from "node:assert/strict";
import {validateConfiguration} from "../lib/workflow-config-validation.ts";
import {predictSchemas} from "../lib/workflow-schema.ts";
import {operatorCatalog} from "../lib/workflow-catalog.ts";

const schema = [{name:"a",type:"int64"},{name:"b",type:"string"}];
const parameters = Object.freeze({columns:Object.freeze(["a"])});
const target = {id:"target",operator:"detect_outliers",configured:true,parameters};
const check = (node=target,input=schema) => validateConfiguration(node,input,operatorCatalog);
test("valid configuration",()=>assert.equal(check().status,"Valid"));
for (const [operator,params] of [
  ["drop_columns",{columns:["a"]}],
  ["rename_columns",{mapping:{a:"renamed"}}],
  ["convert_data_type",{column:"a",target_type:"string"}],
]) test(operator+" invalidates saved reference",()=>{
  const nodes=[{id:"source",operator:"load_dataset",configured:true,parameters:{filename:"sales.csv"}},
    {id:"transform",operator,configured:true,parameters:params},target];
  const edges=[{source:"source",target:"transform"},{source:"transform",target:"target"}];
  const result=check(target,predictSchemas(schema,nodes,edges,operatorCatalog).get("target").input);
  assert.equal(result.status,"Invalid");
  assert.equal(result.issues[0].parameter,"columns");
});
test("dataset replacement",()=>assert.equal(check(target,schema.slice(1)).status,"Invalid"));
test("required field",()=>assert.equal(check({...target,parameters:{}}).status,"Incomplete"));
test("invalid multi selection",()=>assert.equal(check({...target,parameters:{columns:["a","b"]}}).status,"Invalid"));
test("disconnected",()=>assert.equal(check(target,null).status,"Pending Validation"));
test("unknown result",()=>assert.equal(check({...target,operator:"create_bar_chart",parameters:{source_reference:"grouped"}}).status,"Pending Validation"));
test("correction",()=>{assert.equal(check(target,schema.slice(1)).status,"Invalid");assert.equal(check({...target,parameters:{columns:["revenue"]}},[{name:"revenue",type:"float64"}]).status,"Valid")});
test("saved selection and position",()=>{assert.deepEqual(check({...target,position:{x:100,y:20}}),check());check(target,[]);assert.deepEqual(parameters,{columns:["a"]})});

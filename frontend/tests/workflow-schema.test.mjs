import test from "node:test";
import assert from "node:assert/strict";
import {predictSchemas,choices,operandColumn,canonicalOperand} from "../lib/workflow-schema.ts";
import {operatorCatalog} from "../lib/workflow-catalog.ts";

const original = Object.freeze([{name:"a",type:"int64"},{name:"b",type:"float64"},{name:"c",type:"object"}].map(Object.freeze));
function chain(...steps) {
  const nodes = [["load_dataset",{filename:"test.csv"}],...steps].map(([operator,parameters],i)=>({id:String(i),operator,parameters,configured:true,position:{x:-i,y:0}}));
  const edges = nodes.slice(1).map((n,i)=>({source:String(i),target:n.id}));
  return predictSchemas(original,nodes.reverse(),edges.reverse(),operatorCatalog).get(String(steps.length));
}
const calc = ["create_calculated_column",{new_column:"total",operation:"multiply",left:"a",right:"b"}];
test("rename preserves dtype and original",()=>assert.deepEqual(chain(["rename_columns",{mapping:{a:"unit"}}]).output[0],{name:"unit",type:"int64"}));
test("select order",()=>assert.deepEqual(chain(["select_columns",{columns:["c","a"]}]).output,[original[2],original[0]]));
test("drop",()=>assert.deepEqual(chain(["drop_columns",{columns:["b"]}]).output,[original[0],original[2]]));
test("converted date selector",()=>assert.deepEqual(choices("trend_analysis","date_column",chain(["convert_data_type",{column:"c",target_type:"datetime"}]).output),[{name:"c",type:"datetime"}]));
test("calculation numeric",()=>assert.equal(choices("create_bar_chart","y_column",chain(calc).output).at(-1).name,"total"));
test("edges determine order and analysis preserves frame",()=>assert.deepEqual(chain(calc,["drop_columns",{columns:["c"]}],["descriptive_statistics",{}],["create_bar_chart",{}]).input.map(c=>c.name),["a","b","total"]));
test("disconnected",()=>assert.equal(predictSchemas(original,[{id:"x",operator:"select_columns"}],[],operatorCatalog).get("x").input,null));
test("unknown and incomplete stop propagation",()=>{
  for(const step of [["unknown",{}],["rename_columns",{mapping:{a:"b"}}],["select_columns",{columns:[]}],["create_calculated_column",{new_column:"x",operation:"add",left:"a"}]])
    assert.equal(chain(step,calc).input,null);
});
test("frozen metadata unchanged",()=>{chain(calc);assert.deepEqual(original.map(c=>c.name),["a","b","c"])});
test("canonical calculated operands round-trip",()=>{
  assert.equal(operandColumn({type:"column",value:"a"}),"a");
  assert.deepEqual(canonicalOperand("b"),{type:"column",value:"b"});
  assert.equal(operandColumn({type:"constant",value:2}),null);
  assert.equal(chain(["create_calculated_column",{new_column:"total",operation:"multiply",left:{type:"column",value:"a"},right:{type:"column",value:"b"}}]).output.at(-1).name,"total");
});

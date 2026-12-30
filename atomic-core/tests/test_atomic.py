import ast,copy,json,unittest
from pathlib import Path
from sandy_atomic.assembler import build_script
from sandy_atomic.chatbox import generate_code
from sandy_atomic.plan import PlanError,validate_plan

EXAMPLE=Path(__file__).resolve().parents[1]/"examples"/"wind_log_analysis.json"
class Tests(unittest.TestCase):
    def setUp(self):self.plan=json.loads(EXAMPLE.read_text(encoding="utf-8"))
    def test_deterministic_build(self):
        a=build_script(self.plan);self.assertEqual(a,build_script(self.plan));ast.parse(a)
        self.assertIn("'latest_only': True",a)
    def test_chatbox_returns_code_text_without_running_business_files(self):
        result=generate_code(json.dumps(self.plan,ensure_ascii=False))
        self.assertTrue(result["ok"]);self.assertEqual(result["step_count"],5)
        self.assertIn("def run():",result["code"])
    def test_unknown_macro_rejected(self):
        p=copy.deepcopy(self.plan);p["steps"][0]["macro"]="unknown"
        with self.assertRaises(PlanError):validate_plan(p)
    def test_forward_reference_rejected(self):
        p=copy.deepcopy(self.plan);p["steps"][1]["params"]["directory"]="$s5.values"
        with self.assertRaises(PlanError):validate_plan(p)
    def test_code_field_rejected(self):
        p=copy.deepcopy(self.plan);p["steps"][0]["code"]="print(1)"
        with self.assertRaises(PlanError):validate_plan(p)
    def test_write_confirmation(self):
        p={"missing_inputs":[],"steps":[{"id":"s1","macro":"excel.write_cells","params":{"template_path":"a","output_path":"b","values":{},"confirm":False}}]}
        with self.assertRaises(PlanError):validate_plan(p)
    def test_filter_condition_wrong_keys_rejected(self):
        # 回归：模型曾用 column/operator 代替 field/op，校验放行后生成的代码运行期 KeyError
        p=copy.deepcopy(self.plan)
        p["steps"][3]["params"]["conditions"]=[{"column":"停机类别","operator":"=","value":"故障"}]
        with self.assertRaises(PlanError):validate_plan(p)
    def test_aggregate_operations_as_list_rejected(self):
        # 回归：模型曾用 [{type,alias}] 数组代替 {别名:{op,field}} 对象，运行期 AttributeError
        p=copy.deepcopy(self.plan)
        p["steps"][4]["params"]["operations"]=[{"type":"count","alias":"故障次数"}]
        with self.assertRaises(PlanError):validate_plan(p)
    def test_invalid_operator_rejected(self):
        p=copy.deepcopy(self.plan)
        p["steps"][3]["params"]["conditions"]=[{"field":"停机类别","op":"equals","value":"故障"}]
        with self.assertRaises(PlanError):validate_plan(p)
if __name__=="__main__":unittest.main()

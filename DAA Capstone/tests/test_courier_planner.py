import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import unittest
from courier_planner import merge_sort_parcels, knapsack_dp, dijkstra, nearest_neighbour_tour, load_data, run_planner

class TestCourierPlanner(unittest.TestCase):
    def test_merge_sort_priority_and_deadline(self):
        p=[{"id":"x","priority":1,"deadline_hours":1},{"id":"y","priority":3,"deadline_hours":5},{"id":"z","priority":3,"deadline_hours":2}]
        self.assertEqual([x["id"] for x in merge_sort_parcels(p)],["z","y","x"])
    def test_knapsack_optimum(self):
        p=[{"id":"a","weight":2,"value":3},{"id":"b","weight":3,"value":4},{"id":"c","weight":4,"value":5}]
        chosen,value,_=knapsack_dp(p,5)
        self.assertEqual(value,7)
        self.assertEqual({x["id"] for x in chosen},{"a","b"})
    def test_dijkstra(self):
        g={"A":{"B":2,"C":8},"B":{"A":2,"C":1},"C":{"A":8,"B":1}}
        d,prev=dijkstra(g,"A")
        self.assertEqual(d["C"],3)
    def test_tour_closed(self):
        g={"A":{"B":2,"C":5},"B":{"A":2,"C":1},"C":{"A":5,"B":1}}
        route,distance=nearest_neighbour_tour(g,"A",["B","C"])
        self.assertEqual(route[0],route[-1])
        self.assertEqual(set(route),{"A","B","C"})
        self.assertEqual(distance,6)
    def test_sample_dataset(self):
        data=load_data(Path(__file__).resolve().parents[1]/"data"/"sample_small.json")
        result=run_planner(data)
        self.assertLessEqual(result["total_weight"],data["capacity"])
        self.assertEqual(result["route"][0],data["depot"])
        self.assertEqual(result["route"][-1],data["depot"])

    def test_merge_sort_is_stable_for_complete_ties(self):
        p=[{"id":"first","priority":2,"deadline_hours":4},{"id":"second","priority":2,"deadline_hours":4}]
        self.assertEqual([x["id"] for x in merge_sort_parcels(p)],["first","second"])

    def test_knapsack_zero_capacity_selects_nothing(self):
        chosen,value,_=knapsack_dp([{"id":"a","weight":1,"value":9}],0)
        self.assertEqual(chosen,[])
        self.assertEqual(value,0)

    def test_knapsack_rejects_non_positive_weight(self):
        with self.assertRaises(ValueError):
            knapsack_dp([{"id":"a","weight":0,"value":9}],5)

    def test_dijkstra_preserves_unreachable_nodes(self):
        distances,_=dijkstra({"A":{"B":1},"B":{"A":1},"C":{}},"A")
        self.assertEqual(distances["C"],float("inf"))

    def test_dijkstra_rejects_negative_edge_even_in_disconnected_component(self):
        graph={"A":{},"B":{"C":-1},"C":{"B":-1}}
        with self.assertRaises(ValueError):
            dijkstra(graph,"A")

    def test_dijkstra_rejects_unknown_neighbour(self):
        with self.assertRaises(ValueError):
            dijkstra({"A":{"missing":2}},"A")

    def test_tour_rejects_unknown_destination(self):
        with self.assertRaises(ValueError):
            nearest_neighbour_tour({"A":{}},"A",["missing"])

if __name__=="__main__":
    unittest.main()

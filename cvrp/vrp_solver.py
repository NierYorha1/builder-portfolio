import numpy as np
import pandas as pd
import math
from copy import deepcopy

class VRPSolver:
    def __init__(self, data_file):
        self.data = pd.read_excel(data_file)
        self.customers = self.data[['客户点序号', 'X坐标', 'Y坐标', '需求量']].values
        self.num_customers = len(self.customers)
        if not self.num_customers or not np.isfinite(self.customers).all():
            raise ValueError('客户数据为空或含非有限数值')
        if list(self.customers[:, 0]) != list(range(1, self.num_customers + 1)):
            raise ValueError('客户编号须按1至n连续排列')
        if np.any(self.customers[:, 3] <= 0) or np.any(self.customers[:, 3] > 300):
            raise ValueError('客户需求须在(0, 300]内')
        
        # 仓库信息
        self.depot = (30.5, 15.5)
        self.depot_id = 0
        
        # 车辆信息
        self.vehicle_capacity = 300
        
        # 计算距离矩阵
        self.distance_matrix = self.calc_distance_matrix()
        
        # 禁忌搜索参数
        self.tabu_list = []
        self.tabu_tenure = 10
        self.max_iterations = 1000
        self.max_no_improvement = 100
        
    def calc_distance_matrix(self):
        # 所有点：仓库 + 客户
        all_points = [(self.depot_id, self.depot[0], self.depot[1], 0)]
        all_points.extend([(c[0], c[1], c[2], c[3]) for c in self.customers])
        
        n = len(all_points)
        dist_matrix = np.zeros((n, n))
        
        for i in range(n):
            for j in range(n):
                if i != j:
                    dist = math.sqrt((all_points[i][1] - all_points[j][1])**2 + 
                                   (all_points[i][2] - all_points[j][2])**2)
                    # 保留3位小数，截断
                    dist_matrix[i][j] = int(dist * 1000) / 1000
                    
        return dist_matrix
    
    def calc_route_distance(self, route):
        if not route:
            return 0
        
        total_dist = 0
        current = self.depot_id
        
        for customer in route:
            total_dist += self.distance_matrix[current][customer]
            current = customer
        
        # 返回仓库
        total_dist += self.distance_matrix[current][self.depot_id]
        
        return total_dist
    
    def calc_route_demand(self, route):
        return sum(self.customers[c-1][3] for c in route)
    
    def calc_fixed_cost(self, num_vehicles):
        if num_vehicles <= 10:
            return 0
        
        fixed_cost = 0
        for i in range(11, num_vehicles + 1):
            fixed_cost += 100 + 50 * (i - 11)
        
        return fixed_cost
    
    def calc_total_cost(self, solution):
        total_dist = sum(self.calc_route_distance(route) for route in solution)
        fixed_cost = self.calc_fixed_cost(len(solution))
        
        return total_dist + fixed_cost, fixed_cost
    
    def generate_initial_solution(self):
        unvisited = set(range(1, self.num_customers + 1))
        solution = []
        
        while unvisited:
            route = []
            current_load = 0
            current_pos = self.depot_id
            
            while unvisited:
                nearest_customer = None
                nearest_dist = float('inf')
                
                for customer in unvisited:
                    customer_demand = self.customers[customer-1][3]
                    
                    if current_load + customer_demand <= self.vehicle_capacity:
                        dist = self.distance_matrix[current_pos][customer]
                        if dist < nearest_dist:
                            nearest_dist = dist
                            nearest_customer = customer
                
                if nearest_customer is None:
                    break
                
                route.append(nearest_customer)
                unvisited.remove(nearest_customer)
                current_load += self.customers[nearest_customer-1][3]
                current_pos = nearest_customer
            
            if route:
                solution.append(route)
        
        return solution
    
    def generate_neighbors(self, solution):
        neighbors = []
        
        # 2-opt
        for route_idx, route in enumerate(solution):
            if len(route) >= 4:
                for i in range(len(route) - 1):
                    for j in range(i + 2, len(route)):
                        new_solution = deepcopy(solution)
                        new_route = route[:i+1] + route[i+1:j+1][::-1] + route[j+1:]
                        new_solution[route_idx] = new_route
                        neighbors.append(new_solution)
        
        # relocate
        for i, route1 in enumerate(solution):
            for j, customer in enumerate(route1):
                for k, route2 in enumerate(solution):
                    if i != k:
                        demand = self.customers[customer-1][3]
                        if self.calc_route_demand(route2) + demand <= self.vehicle_capacity:
                            new_solution = deepcopy(solution)
                            new_solution[i] = route1[:j] + route1[j+1:]
                            new_solution[k] = route2 + [customer]
                            new_solution = [r for r in new_solution if r]
                            neighbors.append(new_solution)
        
        # swap
        for i, route1 in enumerate(solution):
            for j, customer1 in enumerate(route1):
                for k, route2 in enumerate(solution):
                    if i < k:
                        for l, customer2 in enumerate(route2):
                            demand1 = self.customers[customer1-1][3]
                            demand2 = self.customers[customer2-1][3]
                            
                            if (self.calc_route_demand(route1) - demand1 + demand2 <= self.vehicle_capacity and
                                self.calc_route_demand(route2) - demand2 + demand1 <= self.vehicle_capacity):
                                
                                new_solution = deepcopy(solution)
                                new_route1 = route1[:j] + [customer2] + route1[j+1:]
                                new_route2 = route2[:l] + [customer1] + route2[l+1:]
                                new_solution[i] = new_route1
                                new_solution[k] = new_route2
                                neighbors.append(new_solution)
        
        return neighbors
    
    def is_tabu(self, move):
        return move in self.tabu_list
    
    def update_tabu_list(self, move):
        self.tabu_list.append(move)
        if len(self.tabu_list) > self.tabu_tenure:
            self.tabu_list.pop(0)
    
    def solve(self):
        print("开始求解VRP问题...")
        self.tabu_list.clear()
        self.iterations_run = 0
        self.best_found_iteration = 0
        self.stop_reason = 'max_iterations'
        self.improvement_trace = []
        
        # 初始解
        current_solution = self.generate_initial_solution()
        current_cost, current_fixed_cost = self.calc_total_cost(current_solution)
        current_distance = sum(self.calc_route_distance(route) for route in current_solution)
        
        best_solution = deepcopy(current_solution)
        best_cost = current_cost
        best_fixed_cost = current_fixed_cost
        best_distance = current_distance
        
        print(f"初始解: 车辆数={len(current_solution)}, 总距离={current_distance:.3f}, 固定成本={current_fixed_cost}, 总成本={current_cost:.3f}")
        
        no_improvement = 0
        self.initial_solution = deepcopy(current_solution)
        self.initial_cost = float(current_cost)
        self.improvement_trace.append({'iteration': 0, 'cost': float(best_cost)})
        
        for iteration in range(self.max_iterations):
            self.iterations_run = iteration + 1
            neighbors = self.generate_neighbors(current_solution)
            
            if not neighbors:
                self.stop_reason = 'no_neighbors'
                break
            
            best_neighbor = None
            best_neighbor_cost = float('inf')
            best_neighbor_move = None
            
            for neighbor in neighbors:
                neighbor_cost, _ = self.calc_total_cost(neighbor)
                # Exact solution-state tabu avoids hash collisions.
                move = tuple(tuple(route) for route in neighbor)
                
                if not self.is_tabu(move) or neighbor_cost < best_cost:
                    if neighbor_cost < best_neighbor_cost:
                        best_neighbor = neighbor
                        best_neighbor_cost = neighbor_cost
                        best_neighbor_move = move
            
            if best_neighbor:
                current_solution = best_neighbor
                current_cost = best_neighbor_cost
                
                if best_neighbor_move is not None:
                    self.update_tabu_list(best_neighbor_move)
                
                if current_cost < best_cost:
                    best_solution = deepcopy(current_solution)
                    best_cost = current_cost
                    best_fixed_cost = self.calc_fixed_cost(len(best_solution))
                    best_distance = sum(self.calc_route_distance(route) for route in best_solution)
                    no_improvement = 0
                    self.best_found_iteration = iteration + 1
                    self.improvement_trace.append({'iteration': iteration + 1, 'cost': float(best_cost)})
                    
                    print(f"迭代 {iteration + 1}: 找到更好解! 车辆数={len(best_solution)}, 总距离={best_distance:.3f}, 固定成本={best_fixed_cost}, 总成本={best_cost:.3f}")
                else:
                    no_improvement += 1
            else:
                no_improvement += 1
            
            if no_improvement >= self.max_no_improvement:
                self.stop_reason = 'no_improvement_limit'
                print(f"连续{self.max_no_improvement}次迭代无改进，提前终止")
                break
        
        return best_solution, best_cost, best_fixed_cost, best_distance
    
    def print_solution(self, solution, total_cost, fixed_cost, total_distance):
        print("\n" + "="*50)
        print("VRP求解结果")
        print("="*50)
        
        print("\n路线规划:")
        for i, route in enumerate(solution, 1):
            route_str = f"车辆{i}: 0"
            for customer in route:
                route_str += f"-{customer}"
            route_str += "-0"
            print(route_str)
            print(f"  路线距离: {self.calc_route_distance(route):.3f}")
            print(f"  路线需求: {self.calc_route_demand(route)}")
            print()
        
        print(f"使用车辆总数: {len(solution)}")
        print(f"总路径长度: {total_distance:.3f}")
        print(f"总固定成本: {fixed_cost}")
        print(f"最终目标值（总距离+固定成本）: {total_cost:.3f}")
        print("="*50)


def main():
    solver = VRPSolver('期末大作业-数据.xlsx')
    solution, total_cost, fixed_cost, total_distance = solver.solve()
    solver.print_solution(solution, total_cost, fixed_cost, total_distance)


if __name__ == "__main__":
    main()

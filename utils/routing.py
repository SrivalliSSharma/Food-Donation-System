import heapq
import numpy as np

def heuristic(a, b):
    """Calculate Manhattan distance as the heuristic for A*."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

def get_neighbors(node, grid_shape, obstacles):
    """Retrieve 4-directional valid neighbors that are not obstacles."""
    neighbors = []
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)] # Up, Down, Left, Right
    r, c = grid_shape
    
    for dr, dc in directions:
        nr, nc = node[0] + dr, node[1] + dc
        if 0 <= nr < r and 0 <= nc < c:
            if (nr, nc) not in obstacles:
                neighbors.append((nr, nc))
    return neighbors

def a_star_search(start, goal, grid_shape=(10, 10), obstacles=None):
    """
    Finds the shortest path on a grid from start to goal using the A* Algorithm.
    obstacles: set of (row, col) coordinates representing blocked streets or buildings.
    """
    if obstacles is None:
        obstacles = set()
        
    # Priority queue holds: (f_score, current_node)
    open_set = []
    heapq.heappush(open_set, (0, start))
    
    came_from = {}
    g_score = {start: 0}
    f_score = {start: heuristic(start, goal)}
    
    while open_set:
        _, current = heapq.heappop(open_set)
        
        if current == goal:
            # Reconstruct path
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.append(start)
            path.reverse()
            return path, g_score[goal]
            
        for neighbor in get_neighbors(current, grid_shape, obstacles):
            # Distance between adjacent nodes is 1 unit
            tentative_g = g_score[current] + 1
            
            if neighbor not in g_score or tentative_g < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                f_score[neighbor] = tentative_g + heuristic(neighbor, goal)
                heapq.heappush(open_set, (f_score[neighbor], neighbor))
                
    return None, float('inf') # No path found

def dijkstra_search(start, goal, grid_shape=(10, 10), obstacles=None):
    """
    Finds the shortest path using Dijkstra's Algorithm (equivalent to A* with 0 heuristic).
    """
    if obstacles is None:
        obstacles = set()
        
    open_set = []
    heapq.heappush(open_set, (0, start))
    
    came_from = {}
    distances = {start: 0}
    
    while open_set:
        dist, current = heapq.heappop(open_set)
        
        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.append(start)
            path.reverse()
            return path, dist
            
        for neighbor in get_neighbors(current, grid_shape, obstacles):
            new_dist = dist + 1
            if neighbor not in distances or new_dist < distances[neighbor]:
                came_from[neighbor] = current
                distances[neighbor] = new_dist
                heapq.heappush(open_set, (new_dist, neighbor))
                
    return None, float('inf')

def generate_optimized_delivery_route(donor_lat, donor_lng, ngo_lat, ngo_lng):
    """
    Maps real coordinates to a simulated 10x10 grid, executes A*, and returns coordinates,
    distance in km, and step directions.
    """
    # Map lat/lng fractional offsets to integer grid indices (0-9)
    # Anchor point: City center around (40.7128, -74.0060)
    def map_to_grid(lat, lng):
        r = int(min(9, max(0, (lat - 40.69) / 0.04 * 10)))
        c = int(min(9, max(0, (lng - (-74.03)) / 0.05 * 10)))
        return (r, c)
        
    start_grid = map_to_grid(donor_lat, donor_lng)
    goal_grid = map_to_grid(ngo_lat, ngo_lng)
    
    # Define some static obstacles (e.g. buildings, congestion zones)
    obstacles = {(3, 4), (4, 4), (5, 4), (6, 4), (3, 7), (4, 7), (5, 7)}
    
    # Ensure start and goal are not inside obstacles
    obstacles.discard(start_grid)
    obstacles.discard(goal_grid)
    
    path, grid_distance = a_star_search(start_grid, goal_grid, grid_shape=(10, 10), obstacles=obstacles)
    
    # If search failed, clear obstacles and run again to guarantee path
    if path is None:
        path, grid_distance = a_star_search(start_grid, goal_grid, grid_shape=(10, 10), obstacles=set())
        
    # Scale grid distance to real-world estimate (e.g. 1 grid step = 1.2 km)
    real_distance_km = round(grid_distance * 1.2, 2)
    
    # Return details
    return {
        'grid_start': start_grid,
        'grid_goal': goal_grid,
        'grid_path': path,
        'distance_km': real_distance_km,
        'obstacles': list(obstacles)
    }

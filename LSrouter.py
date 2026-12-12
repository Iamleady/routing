####################################################
# LSrouter.py
# Name:
# HUID:
#####################################################

import json
from router import Router
from packet import Packet


class LSrouter(Router):
    """Link state routing protocol implementation.

    Add your own class fields and initialization code (e.g. to create forwarding table
    data structures). See the `Router` base class for docstrings of the methods to
    override.
    """

    def __init__(self, addr, heartbeat_time):
        Router.__init__(self, addr)  # Initialize base class - DO NOT REMOVE
        self.heartbeat_time = heartbeat_time
        self.last_time = 0
        self.neighbors = {}
        self.my_links = {}
        self.seq_num = 0
        self.lsdb = {self.addr: (0, {})}
        self.fwd_table = {}






    def run_dijkstra(self):
        all_nodes = []
        for u in self.lsdb:
            if u not in all_nodes:
                all_nodes.append(u)
            links = self.lsdb[u][1]
            for v in links:
                if v not in all_nodes:
                    all_nodes.append(v)

        dist = {}
        prev = {}
        unvisited = set()
        for node in all_nodes:
            dist[node] = float("inf")
            unvisited.add(node)
        dist[self.addr] = 0

        while len(unvisited) > 0:
            u = None
            min_d = float("inf")
            for node in unvisited:
                if dist[node] < min_d:
                    min_d = dist[node]
                    u = node

            if u is None:
                break
            unvisited.remove(u)

            if u in self.lsdb:
                links = self.lsdb[u][1]
                for v in links:
                    cost = links[v]
                    if v in unvisited:
                        new_dist = dist[u] + cost
                        if new_dist < dist[v]:
                            dist[v] = new_dist
                            prev[v] = u

        new_fwd_table = {}
        for dst in dist:
            if dst == self.addr or dist[dst] == float("inf"):
                continue
            curr = dst
            while curr in prev and prev[curr] != self.addr:
                curr = prev[curr]

            for port in self.neighbors:
                if self.neighbors[port][0] == curr:
                    new_fwd_table[dst] = port
                    break

        self.fwd_table = new_fwd_table






    def flood_lsp(self, origin, seq_num, links, exclude_port=None):
        content = json.dumps({"origin": origin, "seq_num": seq_num, "links": links})
        for port in self.neighbors:
            if port != exclude_port:
                endpoint = self.neighbors[port][0]
                pkt = Packet(Packet.ROUTING, self.addr, endpoint, content=content)
                self.send(port, pkt)






    def broadcast_my_lsp(self):
        self.seq_num += 1
        self.lsdb[self.addr] = (self.seq_num, dict(self.my_links))
        self.flood_lsp(self.addr, self.seq_num, self.my_links)






    def handle_packet(self, port, packet):
        """Process incoming packet."""
        if packet.is_traceroute:
            if packet.dst_addr in self.fwd_table:
                out_port = self.fwd_table[packet.dst_addr]
                self.send(out_port, packet)
        else:
            data = json.loads(packet.content)
            origin = data["origin"]
            seq_num = data["seq_num"]
            links = data["links"]

            if origin == self.addr:
                return

            if origin not in self.lsdb or seq_num > self.lsdb[origin][0]:
                need_update = False
                if origin not in self.lsdb or self.lsdb[origin][1] != links:
                    need_update = True
                self.lsdb[origin] = (seq_num, links)
                if need_update:
                    self.run_dijkstra()
                self.flood_lsp(origin, seq_num, links, exclude_port=port)






    def handle_new_link(self, port, endpoint, cost):
        """Handle new link."""
        self.neighbors[port] = (endpoint, cost)
        self.my_links[endpoint] = cost
        self.broadcast_my_lsp()
        self.run_dijkstra()

        for origin in self.lsdb:
            if origin != self.addr:
                seq_num, links = self.lsdb[origin]
                content = json.dumps({"origin": origin, "seq_num": seq_num, "links": links})
                pkt = Packet(Packet.ROUTING, self.addr, endpoint, content=content)
                self.send(port, pkt)






    def handle_remove_link(self, port):
        """Handle removed link."""
        if port in self.neighbors:
            del self.neighbors[port]
        self.my_links = {}
        for p in self.neighbors:
            ep, cost = self.neighbors[p]
            self.my_links[ep] = cost
        self.broadcast_my_lsp()
        self.run_dijkstra()






    def handle_time(self, time_ms):
        """Handle current time."""
        if time_ms - self.last_time >= self.heartbeat_time:
            self.last_time = time_ms
            self.broadcast_my_lsp()






    def __repr__(self):
        """Representation for debugging in the network visualizer."""
        text = "LSrouter(addr=" + str(self.addr) + ", seq_num=" + str(self.seq_num) + ")\n"
        text += "Forwarding table:\n"
        for dst in sorted(self.fwd_table.keys()):
            port = self.fwd_table[dst]
            hop = self.neighbors[port][0] if port in self.neighbors else "?"
            text += "  " + str(dst) + " -> port " + str(port) + " (next hop " + str(hop) + ")\n"
        return text

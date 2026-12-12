####################################################
# DVrouter.py
# Name:
# HUID:
#####################################################

import json
from router import Router
from packet import Packet

INFINITY = 16


class DVrouter(Router):
    """Distance vector routing protocol implementation.

    Add your own class fields and initialization code (e.g. to create forwarding table
    data structures). See the `Router` base class for docstrings of the methods to
    override.
    """

    def __init__(self, addr, heartbeat_time):
        Router.__init__(self, addr)  # Initialize base class - DO NOT REMOVE
        self.heartbeat_time = heartbeat_time
        self.last_time = 0
        self.neighbors = {}
        self.neighbor_dvs = {}
        self.dv = {self.addr: 0}
        self.next_hop = {}
        self.fwd_table = {}






    def update_routing_table(self):
        all_dsts = [self.addr]
        for port in self.neighbors:
            nbr = self.neighbors[port][0]
            if nbr not in all_dsts:
                all_dsts.append(nbr)
        for nbr in self.neighbor_dvs:
            for dst in self.neighbor_dvs[nbr]:
                if dst not in all_dsts:
                    all_dsts.append(dst)

        new_dv = {self.addr: 0}
        new_next_hop = {}
        new_fwd_table = {}

        for dst in all_dsts:
            if dst == self.addr:
                continue

            best_cost = INFINITY
            best_port = None
            best_hop = None

            for port in sorted(self.neighbors.keys()):
                nbr, link_cost = self.neighbors[port]
                if nbr == dst:
                    if link_cost < best_cost:
                        best_cost = link_cost
                        best_port = port
                        best_hop = nbr

                if nbr in self.neighbor_dvs:
                    if dst in self.neighbor_dvs[nbr]:
                        cand_cost = link_cost + self.neighbor_dvs[nbr][dst]
                        if cand_cost < best_cost:
                            best_cost = cand_cost
                            best_port = port
                            best_hop = nbr

            if best_cost < INFINITY:
                new_dv[dst] = best_cost
                new_fwd_table[dst] = best_port
                new_next_hop[dst] = best_hop

        changed = False
        if new_dv != self.dv or new_next_hop != self.next_hop:
            changed = True

        self.dv = new_dv
        self.next_hop = new_next_hop
        self.fwd_table = new_fwd_table
        return changed






    def send_dv_to_neighbors(self):
        for port in self.neighbors:
            nbr = self.neighbors[port][0]
            dv_copy = {}
            for dst in self.dv:
                if dst in self.next_hop and self.next_hop[dst] == nbr:
                    dv_copy[dst] = INFINITY
                else:
                    dv_copy[dst] = self.dv[dst]

            content = json.dumps(dv_copy)
            pkt = Packet(Packet.ROUTING, self.addr, nbr, content=content)
            self.send(port, pkt)






    def handle_packet(self, port, packet):
        """Process incoming packet."""
        if packet.is_traceroute:
            if packet.dst_addr in self.fwd_table:
                out_port = self.fwd_table[packet.dst_addr]
                self.send(out_port, packet)
        else:
            if port not in self.neighbors:
                return
            sender = self.neighbors[port][0]
            received_dv = json.loads(packet.content)

            if sender not in self.neighbor_dvs or self.neighbor_dvs[sender] != received_dv:
                self.neighbor_dvs[sender] = received_dv
                changed = self.update_routing_table()
                if changed:
                    self.send_dv_to_neighbors()






    def handle_new_link(self, port, endpoint, cost):
        """Handle new link."""
        self.neighbors[port] = (endpoint, cost)
        self.update_routing_table()
        self.send_dv_to_neighbors()






    def handle_remove_link(self, port):
        """Handle removed link."""
        if port in self.neighbors:
            endpoint = self.neighbors[port][0]
            del self.neighbors[port]

            still_connected = False
            for p in self.neighbors:
                if self.neighbors[p][0] == endpoint:
                    still_connected = True
                    break
            if not still_connected and endpoint in self.neighbor_dvs:
                del self.neighbor_dvs[endpoint]

        self.update_routing_table()
        self.send_dv_to_neighbors()






    def handle_time(self, time_ms):
        """Handle current time."""
        if time_ms - self.last_time >= self.heartbeat_time:
            self.last_time = time_ms
            self.send_dv_to_neighbors()






    def __repr__(self):
        """Representation for debugging in the network visualizer."""
        text = "DVrouter(addr=" + str(self.addr) + ")\n"
        text += "Forwarding table:\n"
        for dst in sorted(self.fwd_table.keys()):
            port = self.fwd_table[dst]
            hop = self.next_hop[dst]
            cost = self.dv[dst]
            text += "  " + str(dst) + " -> port " + str(port) + " (next hop " + str(hop) + ", cost " + str(cost) + ")\n"
        return text

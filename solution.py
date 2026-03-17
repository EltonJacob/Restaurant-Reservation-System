class RestaurantReservation:
    def __init__(self):
        self.tables = {}
        self.reservations = {}
        self.guests = {}
        self.reservationsCount = 1
        self.waitList = {}
        self.blacklist = {}
        self.blacklistCount = 0
    
    def addTable(self,timestamp,tableId,capacity)->bool:
        if tableId in self.tables:
            return False
        self.tables[tableId] = {
            'createAt':timestamp,
            'capacity':capacity
        }
        return True
    def _overlaps(self,s1,e1,s2,e2):
        return not (e1<=s2 or e2<=s1)
    
    def addGuest(self,timestamp,guestId)->bool:
        if guestId in self.guests:
            return False
        self.guests[guestId] = {
            'createAt':timestamp
        }
        return True

    
    def reserve(self,timestamp,guestId,partySize)->str|None:
        if guestId in self.blacklist:
            return None
        self.addGuest(timestamp,guestId)
        tables = [(tId,info['capacity']) for tId,info in self.tables.items() if info['capacity']>=partySize]
        tables = sorted(tables,key=lambda x:x[1])
        if len(tables)==0:
            return None
        tableId = None
        for table in tables:
            reservation = [rId for rId,info in self.reservations.items() if info['tableId']==table[0] and self._overlaps(timestamp, timestamp+5400, info['startTime'], info['endTime']) and info['status']=='active']
            if len(reservation)>0:
                continue
            tableId = table[0]
            break
        if tableId is None:
            return None
        resId = f"res_{self.reservationsCount}"
        self.reservationsCount += 1
        self.reservations[resId] = {
            'guestId':guestId,
            'tableId':tableId,
            'startTime':timestamp,
            'endTime':timestamp+5400,
            'partySize':partySize,
            'status':'active',
            'show':None
        }
        return resId
    
    def cancelReservation(self,timestamp,reservationId)->bool:
        if reservationId not in self.reservations:
            return False
        self.reservations[reservationId]['status'] = 'canceled'
        self.processWaitlist(timestamp)
        return True
    
    def findAvailableTables(self,timestamp,partySize,startTime)->list[str]:
        tables = []
        for tId,info in self.tables.items():
            res = [rId for rId,details in self.reservations.items() if details['tableId']==tId and self._overlaps(startTime, startTime+5400, details['startTime'], details['endTime']) and details['status']=='active']
            if len(res)>0 or info['capacity']<partySize:
                continue
            tables.append((tId,info['capacity']))
        tables = sorted(tables,key=lambda x:(x[1],x[0]))
        return [val[0] for val in tables]
    
    def updateReservationStatus(self,timestamp)->None:
        for info in self.reservations.values():
            if info['endTime']<=timestamp and info['status'] == 'active':
                info['status']='expired'
    
    def guestReservation(self,timestamp,guestId)->list[str]:
        self.updateReservationStatus(timestamp)
        if guestId not in self.guests:
            return []
        reservations = [f"{rId}:{info['tableId']}:{info['startTime']}:{info['endTime']}" for rId,info in self.reservations.items() if info['guestId']==guestId]
        return reservations
    
    def markNoShow(self,timestamp,reservationId)->bool:
        if reservationId not in self.reservations:
            return False
        res = self.reservations[reservationId]
        res['show']=False
        return True
    
    def joinWaitList(self,timestamp,guestId,partSize,isVip)->int:
        if guestId not in self.guests:
            return 0
        if partSize not in self.waitList:
            self.waitList[partSize] = []
        if isVip:
            self.waitList[partSize].insert(0,{'guestId':guestId,'isVip':isVip,'timestamp':timestamp})
        else:
            self.waitList[partSize].append({'guestId':guestId,'isVip':isVip,'timestamp':timestamp})
        position = 0
        for     size, entries in self.waitList.items():
            for entry in entries:
                position += 1
                if entry['guestId'] == guestId and size == partSize:
                    return position
        return position
    
    def getWaitlistPosition(self,timestamp,guestId)->int|None:
        position = 0
        for size, entries in self.waitList.items():
            for entry in entries:
                position += 1
                if entry['guestId'] == guestId:
                    return position
        return None
    
    def processWaitlist(self,timestamp)->int:
        seated = 0
        for partySize,queue in self.waitList.items():
            while queue:
                guest = queue[0]
                resId = self.reserve(timestamp,guest['guestId'],partySize)
                if resId is None:
                    break
                queue.pop(0)
                seated += 1
        return seated

    def getTableRevenue(self,timestamp,tableId,startTime,endTime)->int:
        if tableId not in self.tables:
            return 0
        table = self.tables[tableId]
        result = 0
        partySizes = [info['partySize'] for info in self.reservations.values() if info['tableId']==tableId and startTime <= info['startTime'] <= endTime and info['status'] not in ('canceled',) and info['show'] != False]
        for val in partySizes:
            result += val * 25
        return result
    
    def getPeakHours(self,timestamp,startTime,endTime)->list[str]:
        buckets = {}
        for rId,info in self.reservations.items():
            if info['startTime']<=endTime and info['endTime']>startTime and info['status']=='active':
                bucketSize = (info['startTime']//3600)*3600
                if bucketSize not in buckets:
                    buckets[bucketSize] = 0
                buckets[bucketSize]+=1
        buckets = sorted(buckets.items(),key=lambda x:(-x[1],x[0]))
        return [f"{val[0]}:{val[1]}" for val in buckets[:3]]
    

    def getNoShowRate(self,timestamp)->float:
        total = len(self.reservations)
        noShow = sum(1 for info in self.reservations.values() if info['show'] == False)
        return 0.0 if total == 0 else noShow / total
    
    def blacklistGuest(self,timestamp,guestId,reason)->bool:
        if guestId not in self.guests:
            return False
        self.blacklist[guestId] = {
            'reason':reason
        }
        return True


    

            



        
    


    




if __name__ == "__main__":
    rr = RestaurantReservation()
    assert(rr.addTable(1,"table1",10))==True
    assert(rr.addTable(1,"table2",8))==True
    assert(rr.reserve(1,"guest1",8)) == "res_1"
    assert(rr.reserve(1,"guest1",4)) == "res_2"
    assert(rr.cancelReservation(1,"res_1"))== True
    print(rr.findAvailableTables(1,5,1))
    print(rr.guestReservation(1,'guest1'))
    assert(rr.markNoShow(1,'res_2'))




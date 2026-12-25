from direct.directnotify.DirectNotifyGlobal import directNotify


class DatabaseObject:
    """
    Writes fields of a distributed object straight to the database. This is
    for objects that may no longer exist on the state server, such as a toon
    whose player has just disconnected.
    """
    notify = directNotify.newCategory('DatabaseObject')

    def __init__(self, air, doId):
        self.air = air
        self.doId = doId

    def storeObject(self, do, fields):
        dclass = self.air.dclassesByName[do.__class__.__name__]
        values = {}
        for fieldName in fields:
            if dclass.getFieldByName(fieldName) is None:
                self.notify.warning('Field %s not defined.' % fieldName)
                continue
            getter = getattr(do, 'get' + fieldName[len('set'):])
            values[fieldName] = (getter(),)

        if values:
            self.air.dbInterface.updateObject(self.air.dbId, self.doId, dclass, values)

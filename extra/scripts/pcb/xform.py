"""Translate every absolute point of a footprint definition (protobuf) by (dx, dy) nm."""
POINT_FIELDS = {'position', 'start', 'end', 'center', 'top_left', 'bottom_right', 'mid', 'point',
                'control1', 'control2', 'radius_point'}
SKIP_TYPES = {'kiapi.board.types.Footprint3DModel', 'kiapi.board.types.PadStack'}


def translate(msg, dx, dy):
    d = msg.DESCRIPTOR
    if d.full_name in SKIP_TYPES:
        return
    if d.full_name == 'kiapi.common.types.Vector2':
        return
    for f, v in msg.ListFields():
        if f.message_type is None:
            continue
        if f.message_type.full_name == 'kiapi.common.types.Vector2' and f.name in POINT_FIELDS:
            if f.label == f.LABEL_REPEATED:
                for p in v:
                    p.x_nm += dx; p.y_nm += dy
            else:
                v.x_nm += dx; v.y_nm += dy
            continue
        if f.message_type.full_name == 'google.protobuf.Any':
            continue
        if f.label == f.LABEL_REPEATED:
            for x in v:
                translate(x, dx, dy)
        else:
            translate(v, dx, dy)

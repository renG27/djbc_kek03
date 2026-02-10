import logging
from odoo import models, fields, api

_logger = logging.getLogger(__name__)

class DJBCPosisiWIP(models.Model):
    _name = 'djbc.posisi.wip'
    _description = 'DJBC Laporan Posisi WIP'
    _rec_name = 'kode_barang'

    sequence = fields.Integer(string='No', readonly=True)
    kategori_barang = fields.Char(string='Kategori Barang', readonly=True)
    tgl_penerimaan = fields.Date(string='Tgl Penerimaan')
    kode_barang = fields.Char(string='Kode Barang')
    nama_barang = fields.Char(string='Nama Barang')
    jumlah = fields.Float(string='Jumlah')
    satuan = fields.Char(string='Satuan')
    warehouse = fields.Char(string='Warehouse')

    @api.model
    def init(self):
        self.env.cr.execute("""
        DROP FUNCTION IF EXISTS djbc_posisi_wip(DATE, DATE);
        CREATE OR REPLACE FUNCTION djbc_posisi_wip(date_start DATE, date_end DATE)
        RETURNS VOID AS $BODY$
        DECLARE
            csr cursor for
                SELECT 
                    ROW_NUMBER() OVER (ORDER BY p.default_code) as sequence,
                    p.default_code as kode_barang,
                    COALESCE(pt.name->>'en_US', pt.name->>'id_ID', pt.name->>0) as nama_barang,
                    cat.name as kategori_barang,
                    round(cast(sum(sq.quantity) as "numeric"),2) as jumlah,
                    COALESCE(u.name->>'en_US', u.name->>'id_ID', u.name->>0) as satuan,
                    sl.complete_name as warehouse
                FROM stock_quant sq
                LEFT JOIN stock_location sl ON sq.location_id=sl.id
                LEFT JOIN product_product p ON sq.product_id=p.id
                LEFT JOIN product_template pt ON p.product_tmpl_id=pt.id
                LEFT JOIN uom_uom u ON pt.uom_id=u.id
                LEFT JOIN djbc_categs cat ON pt.djbc_category_id = cat.id
                WHERE sq.quantity > 0 AND (cat.name = 'BARANG SETENGAH JADI' OR sl.complete_name = 'WH/Pre-Production')
                GROUP BY 
                    p.default_code, 
                    COALESCE(pt.name->>'en_US', pt.name->>'id_ID', pt.name->>0), 
                    cat.name, 
                    COALESCE(u.name->>'en_US', u.name->>'id_ID', u.name->>0), 
                    sl.complete_name;
        begin
            delete from djbc_posisi_wip;
            for rec in csr loop
                insert into djbc_posisi_wip (sequence, kode_barang, nama_barang, kategori_barang, jumlah, satuan, warehouse) 
                    values (rec.sequence, rec.kode_barang, rec.nama_barang, rec.kategori_barang, rec.jumlah, rec.satuan, rec.warehouse);
            end loop;
        end;
        $BODY$
        LANGUAGE plpgsql;
        """)
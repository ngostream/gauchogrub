import HallCard from "./HallCard.jsx"
import Container from 'react-bootstrap/Container'
import Row from 'react-bootstrap/Row'
import Col from 'react-bootstrap/Col'
import Nav from './Nav.jsx'

import "../App.css"

export default function DisplayHalls({ menu }){
    return(
        <>
            <Container>
            <Nav/>
                <br/>
            <Row>
                <Col sm = {12} md = {6} className = "pb-3">
                    <HallCard menu={menu} hN = "Carrillo Dining Commons"/>
                </Col>
                <Col  sm = {12} md = {6} className = "pb-3">
                    <HallCard menu={menu} hN = "De La Guerra Dining Commons"/>
                </Col>
                <Col  sm = {12} md = {6} className = "pb-4">
                    <HallCard menu={menu} hN = "Portola Dining Commons"/>
                </Col>
                <Col sm = {12} md = {6} className = "pb-4">
                    <HallCard menu={menu} hN = "Ortega Takeout"/>
                </Col>
            </Row>

        </Container>
        </>
    )
}







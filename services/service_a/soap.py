
from pathlib import Path
import xml.etree.ElementTree as ET

from fastapi import APIRouter, Request, Response
from fastapi.responses import FileResponse

from services.service_a.grpc_client import (
    CreditServiceClient,
    CreditServiceError,
)


SOAP_NS = "http://schemas.xmlsoap.org/soap/envelope/"
SERVICE_NS = "http://sams.edu/scm4315/soap"

ET.register_namespace("soap", SOAP_NS)
ET.register_namespace("scm", SERVICE_NS)

WSDL_PATH = Path(__file__).parent / "availability.wsdl"


def local_name(tag: str) -> str:
    """Return an XML tag name without its namespace."""
    return tag.split("}", 1)[-1]


def create_soap_response(resource_id: str, result) -> bytes:
    """Build a SOAP 1.1 success response."""

    envelope = ET.Element(f"{{{SOAP_NS}}}Envelope")
    body = ET.SubElement(envelope, f"{{{SOAP_NS}}}Body")

    response = ET.SubElement(
        body,
        f"{{{SERVICE_NS}}}GetAvailabilityResponse",
    )

    ET.SubElement(
        response,
        f"{{{SERVICE_NS}}}resourceId",
    ).text = resource_id

    ET.SubElement(
        response,
        f"{{{SERVICE_NS}}}capacity",
    ).text = str(result.capacity)

    ET.SubElement(
        response,
        f"{{{SERVICE_NS}}}reserved",
    ).text = str(result.reserved)

    ET.SubElement(
        response,
        f"{{{SERVICE_NS}}}available",
    ).text = str(result.available)

    return ET.tostring(
        envelope,
        encoding="utf-8",
        xml_declaration=True,
    )


def create_soap_fault(
    message: str,
    fault_code: str = "Server",
) -> bytes:
    """Build a SOAP 1.1 Fault response."""

    envelope = ET.Element(f"{{{SOAP_NS}}}Envelope")
    body = ET.SubElement(envelope, f"{{{SOAP_NS}}}Body")
    fault = ET.SubElement(body, f"{{{SOAP_NS}}}Fault")

    ET.SubElement(fault, "faultcode").text = f"soap:{fault_code}"
    ET.SubElement(fault, "faultstring").text = message

    return ET.tostring(
        envelope,
        encoding="utf-8",
        xml_declaration=True,
    )


def create_soap_router(credit_client: CreditServiceClient):
    router = APIRouter()

    @router.get("/soap", include_in_schema=False)
    def get_wsdl():
        """Return the WSDL document."""

        return FileResponse(
            WSDL_PATH,
            media_type="text/xml",
            filename="availability.wsdl",
        )

    @router.post("/soap", include_in_schema=False)
    async def soap_endpoint(request: Request):
        """Handle SOAP 1.1 GetAvailability requests."""

        request_body = await request.body()

        try:
            root = ET.fromstring(request_body)

            if local_name(root.tag) != "Envelope":
                raise ValueError("Invalid SOAP Envelope.")

            body = next(
                (
                    child
                    for child in root
                    if local_name(child.tag) == "Body"
                ),
                None,
            )

            if body is None:
                raise ValueError("SOAP Body is missing.")

            operation = next(iter(body), None)

            if operation is None:
                raise ValueError("SOAP operation is missing.")

            if local_name(operation.tag) != "GetAvailability":
                raise ValueError("Unsupported SOAP operation.")

            resource_id = None

            for child in operation:
                if local_name(child.tag) == "resourceId":
                    resource_id = child.text
                    break

            if not resource_id or not resource_id.strip():
                raise ValueError("resourceId is required.")

            resource_id = resource_id.strip()

        except (ET.ParseError, ValueError, StopIteration) as error:
            fault = create_soap_fault(str(error), "Client")

            return Response(
                content=fault,
                status_code=500,
                media_type="text/xml",
            )

        try:
            # Get availability from Service B through gRPC.
            result = credit_client.get_availability(resource_id)

            soap_xml = create_soap_response(resource_id, result)

            return Response(
                content=soap_xml,
                status_code=200,
                media_type="text/xml",
            )

        except CreditServiceError as error:
            fault_code = (
                "Client"
                if error.code == "NOT_FOUND"
                else "Server"
            )

            fault = create_soap_fault(
                error.message,
                fault_code,
            )

            return Response(
                content=fault,
                status_code=500,
                media_type="text/xml",
            )

    return router
